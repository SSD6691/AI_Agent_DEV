"""
toolbox/model_catalog.py

The catalogue of AI models the user can choose from - OpenAI models in the cloud and Ollama models
on this computer - with what each one costs, can do and needs, and which one to recommend.

What is in it
  OPENAI_MODELS  20 models. Prices are OpenAI's official Standard prices in US dollars per 1 million
                 tokens (https://developers.openai.com/api/docs/pricing, checked PRICES_CHECKED).
                 "api" says how the model must be called for tool use (measured with real requests):
                   "chat"          - Chat Completions as it is
                   "chat_no_reason" - Chat Completions with reasoning_effort="none" (otherwise OpenAI
                                     refuses tools: Luna, Terra and gpt-5.6-sol models)
                   "responses"     - only the newer Responses API supports tools for this model
  CLOUD_MODELS   other cloud providers, each shown only when its API key is set and valid (ai_provider checks
                 the key with a free model listing): Anthropic Claude, Google Gemini (free tier with daily limits),
                 Groq (free, fast open models) and OpenRouter (one key; only its free ":free" models are listed by
                 default). Prices are approximate (checked CLOUD_PRICES_CHECKED) - see each provider's price page.
  OLLAMA_MODELS  21 model families. "tag" is the size recommended for a small GPU; "size_gb" is its exact
                 download size (Ollama registry); "caps" are its capabilities (tools / vision / thinking /
                 embedding / audio) from ollama.com. Only models with "tools" can use the toolbox.

What it decides
  - which models are available (OpenAI account listing; Ollama installed list),
  - whether a local model fits this computer's GPU (detect_hardware: GPU memory, RAM, free disk),
  - the recommended model (cheapest that fits the task: tools + good quality),
  - the estimated cost of a typical answer, and the price table used for cost estimates
    (MODEL_PRICES_JSON in .env can override prices, e.g. {"gpt-6-luna": [0.10, 0.50]}).

Main functions (all return plain data and never raise on odd input):
  openai_info(model) / ollama_info(name)        -> dict or None
  price(model)                                  -> (input, output) per 1M tokens, or None
  estimate_cost(model, input_tokens, output_tokens, provider)  -> dollars or None
  answer_cost(model)                            -> dollars for a typical answer (3,000 in / 200 out)
  request_options(model)                        -> extra request settings, e.g. {"reasoning_effort": "none"}
  api_mode(model)                               -> "chat" | "chat_no_reason" | "responses"
  is_premium(model)                             -> True for expensive models (admin-only by default)
  detect_hardware(refresh=False)                -> {"gpu", "vram_gb", "ram_gb", "disk_free_gb", ...}
  fit(name, hardware=None)                      -> "gpu" | "partly" | "cpu" | "too_big"
  openai_choices(available_ids=None)            -> list of dicts for a picker (best first)
  ollama_choices(installed=(), hardware=None)   -> list of dicts for a picker (best first)
  recommend_openai(available_ids=None, allowed=None) / recommend_ollama(installed=(), hardware=None) -> name
  label(provider, name, ...)                    -> one line for a picker, e.g. "gpt-6-luna · ⭐ Recommended · …"
  cloud_info(provider, model) / cloud_choices(provider, ids) / choose_cloud_model(provider, ids, preferred)
                                                -> the other cloud providers' models

Example:
  from toolbox import model_catalog as mc
  mc.recommend_openai()            # "gpt-6-luna"
  mc.request_options("gpt-6-luna") # {"reasoning_effort": "none"}
"""

import json
import os
import platform
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

PRICES_CHECKED = "2026-12-21"
CLOUD_PRICES_CHECKED = "2026-12-23"
CLOUD_PROVIDERS = ("anthropic", "gemini", "groq", "openrouter")
CLOUD_NAMES = {"anthropic": "Claude", "gemini": "Gemini", "groq": "Groq", "openrouter": "OpenRouter"}
# provider -> model -> input / output $ per 1M tokens (0 = free tier), tier, verdict, why. The first "recommended"
# model that the account can use is the provider's default.
CLOUD_MODELS = {
    "anthropic": {
        "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "tier": "budget", "verdict": "recommended",
                             "why": "Claude's fastest and cheapest model; good tool use"},
        "claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "tier": "standard", "verdict": "good",
                              "why": "Strong all-rounder for harder questions"},
        "claude-opus-5-5": {"input": 4.00, "output": 20.00, "tier": "premium", "verdict": "good",
                            "why": "Very capable; expensive"},
        "claude-fable-5-2": {"input": 8.00, "output": 40.00, "tier": "premium", "verdict": "good",
                             "why": "Anthropic's most capable model; the most expensive"},
    },
    "gemini": {
        "gemini-flash-lite-latest": {"input": 0.0, "output": 0.0, "tier": "budget", "verdict": "recommended",
                                     "free": True, "why": "Free tier (daily limits); fast and light"},
        "gemini-flash-latest": {"input": 0.0, "output": 0.0, "tier": "budget", "verdict": "good", "free": True,
                                "why": "Free tier (fewer requests a day than Flash-Lite); more capable"},
        "gemini-pro-latest": {"input": None, "output": None, "tier": "premium", "verdict": "good",
                              "why": "Most capable Gemini; no free tier (billing needed)"},
    },
    "groq": {
        "llama-3.3-70b-versatile": {"input": 0.0, "output": 0.0, "tier": "budget", "verdict": "recommended",
                                    "free": True, "why": "Free tier (rate limits); very fast; good tool use"},
        "openai/gpt-oss-120b": {"input": 0.0, "output": 0.0, "tier": "budget", "verdict": "good", "free": True,
                                "why": "Free tier; open-weight OpenAI model, strong reasoning"},
        "openai/gpt-oss-20b": {"input": 0.0, "output": 0.0, "tier": "budget", "verdict": "good", "free": True,
                               "why": "Free tier; smaller and quicker"},
        "qwen/qwen3-32b": {"input": 0.0, "output": 0.0, "tier": "budget", "verdict": "good", "free": True,
                           "why": "Free tier; good at maths and multilingual text"},
    },
    "openrouter": {},                                   # its free models (ids ending ":free") come from its listing
}
_NOT_CHAT = re.compile(r"embed|image|imagen|tts|whisper|audio|veo|guard|moderation|aqa|learnlm|transcrib", re.I)
PRICE_SOURCE = "https://developers.openai.com/api/docs/pricing"
TYPICAL_INPUT, TYPICAL_OUTPUT = 3000, 200          # tokens of a typical answer (question + tools + files)
EMBEDDING, TOOLS, VISION, THINKING, AUDIO = "embedding", "tools", "vision", "thinking", "audio"

# id: input, cached input, output ($ per 1M tokens, Standard, short context), api, tier, verdict, why
OPENAI_MODELS = {
    "gpt-6-luna": {"input": 0.10, "cached": 0.01, "output": 0.50, "api": "chat_no_reason", "tier": "budget",
                   "verdict": "recommended", "why": "Cheapest model, newest generation, fast; tool use tested OK"},
    "gpt-4o-mini": {"input": 0.15, "cached": 0.075, "output": 0.60, "api": "chat", "tier": "budget",
                    "verdict": "good", "why": "Very cheap and well proven; works without special settings"},
    "gpt-5.4-nano": {"input": 0.20, "cached": 0.02, "output": 1.25, "api": "chat", "tier": "budget",
                     "verdict": "good", "why": "Cheap and quick; good for simple questions"},
    "gpt-5.6-luna": {"input": 0.20, "cached": 0.02, "output": 1.20, "api": "chat_no_reason", "tier": "budget",
                     "verdict": "good", "why": "Cheap; earlier Luna generation"},
    "gpt-4.1-nano": {"input": 0.10, "cached": 0.025, "output": 0.40, "api": "chat", "tier": "budget",
                     "verdict": "good", "why": "Very cheap (not on every account)"},
    "gpt-5-nano": {"input": 0.05, "cached": 0.005, "output": 0.40, "api": "chat", "tier": "budget",
                   "verdict": "good", "why": "Very cheap (not on every account)"},
    "gpt-4.1-mini": {"input": 0.40, "cached": 0.10, "output": 1.60, "api": "chat", "tier": "standard",
                     "verdict": "good", "why": "Reliable all-rounder (the previous default)"},
    "gpt-5-mini": {"input": 0.25, "cached": 0.025, "output": 2.00, "api": "chat", "tier": "standard",
                   "verdict": "good", "why": "Balanced (not on every account)"},
    "gpt-5.4-mini": {"input": 0.75, "cached": 0.075, "output": 4.50, "api": "chat", "tier": "standard",
                     "verdict": "upgrade", "why": "Better answers for hard, multi-file questions"},
    "gpt-6.1-terra": {"input": 1.00, "cached": 0.05, "output": 5.00, "api": "chat_no_reason", "tier": "standard",
                      "verdict": "upgrade", "why": "Strong quality at a mid price"},
    "gpt-5.1": {"input": 1.25, "cached": 0.125, "output": 10.00, "api": "chat", "tier": "premium",
                "verdict": "costly", "why": "Flagship of an older generation; costs more than it adds here"},
    "gpt-5": {"input": 1.25, "cached": 0.125, "output": 10.00, "api": "chat", "tier": "premium",
              "verdict": "costly", "why": "Older flagship (not on every account)"},
    "gpt-5.2": {"input": 1.75, "cached": 0.175, "output": 14.00, "api": "chat", "tier": "premium",
                "verdict": "costly", "why": "Flagship; expensive for everyday questions"},
    "gpt-5.3-codex": {"input": 1.75, "cached": 0.175, "output": 14.00, "api": "responses", "tier": "premium",
                      "verdict": "costly", "why": "Made for writing code; expensive for chat"},
    "gpt-5.6-terra": {"input": 2.00, "cached": 0.20, "output": 12.00, "api": "chat_no_reason", "tier": "premium",
                      "verdict": "costly", "why": "Twice the price of gpt-6.1-terra"},
    "gpt-6.2-sol": {"input": 2.00, "cached": 0.10, "output": 10.00, "api": "responses", "tier": "premium",
                    "verdict": "costly", "why": "High quality; 20x the price of Luna"},
    "gpt-5.4": {"input": 2.50, "cached": 0.25, "output": 15.00, "api": "chat", "tier": "premium",
                "verdict": "costly", "why": "Flagship; expensive for everyday questions"},
    "gpt-5.6-sol": {"input": 5.00, "cached": 0.50, "output": 30.00, "api": "chat_no_reason", "tier": "premium",
                    "verdict": "costly", "why": "Very expensive"},
    "gpt-6.3-astra": {"input": 8.00, "cached": 0.40, "output": 40.00, "api": "responses", "tier": "premium",
                      "verdict": "costly", "why": "Top quality; about 80x the price of Luna"},
    "gpt-6-astra": {"input": 10.00, "cached": 1.00, "output": 50.00, "api": "responses", "tier": "premium",
                    "verdict": "costly", "why": "Top quality; very expensive (gpt-6.3-astra is newer and cheaper)"},
    "gpt-5.4-pro": {"input": 30.00, "cached": None, "output": 180.00, "api": "responses", "tier": "premium",
                    "verdict": "costly", "why": "For the hardest problems only; extremely expensive"},
}

# family: tag for a small GPU, its download size (GB), capabilities, kind, verdict, why
OLLAMA_MODELS = {
    "qwen3": {"tag": "4b-instruct", "size_gb": 2.50, "caps": {TOOLS}, "kind": "chat", "verdict": "recommended",
              "why": "Fast: no hidden thinking (about 1 s per answer on a 4 GB GPU); good tool use"},
    "qwen3.5": {"tag": "4b", "size_gb": 3.32, "caps": {TOOLS, VISION, THINKING}, "kind": "chat",
                "verdict": "recommended", "think_off": True,
                "why": "Newest small model; also understands pictures (thinking switched off for speed)"},
    "glm-ocr": {"tag": "latest", "size_gb": 2.66, "caps": {TOOLS, VISION}, "kind": "ocr", "verdict": "good",
                "why": "Specialist for reading text in pictures and scans"},
    "llama3.2": {"tag": "3b", "size_gb": 2.02, "caps": {TOOLS}, "kind": "chat", "verdict": "good",
                 "why": "Small and fast; weaker at multi-step reasoning"},
    "qwen2.5": {"tag": "3b", "size_gb": 1.93, "caps": {TOOLS}, "kind": "chat", "verdict": "good",
                "why": "Small and fast; older than qwen3"},
    "qwen2.5-coder": {"tag": "3b", "size_gb": 1.93, "caps": {TOOLS}, "kind": "chat", "verdict": "good",
                      "why": "Good at code; small"},
    "deepseek-r1": {"tag": "1.5b", "size_gb": 1.12, "caps": {TOOLS, THINKING}, "kind": "chat", "verdict": "weak",
                    "why": "Thinks step by step but the small size makes mistakes; slow answers"},
    "mistral": {"tag": "7b", "size_gb": 4.37, "caps": {TOOLS}, "kind": "chat", "verdict": "large",
                "why": "Good model, but bigger than a 4 GB GPU"},
    "llama3.1": {"tag": "8b", "size_gb": 4.92, "caps": {TOOLS}, "kind": "chat", "verdict": "large",
                 "why": "Good model, but bigger than a 4 GB GPU"},
    "gemma4": {"tag": "e2b", "size_gb": 4.59, "caps": {TOOLS, VISION, THINKING, AUDIO}, "kind": "chat",
               "verdict": "large", "why": "Very capable, but even the smallest size needs about 8 GB of GPU memory"},
    "gpt-oss": {"tag": "20b", "size_gb": 13.79, "caps": {TOOLS, THINKING}, "kind": "chat", "verdict": "large",
                "why": "Needs a 16 GB+ GPU"},
    "qwen4": {"tag": "35b-a3b", "size_gb": 37.0, "caps": {TOOLS, VISION, THINKING}, "kind": "chat", "verdict": "large",
              "think_off": True, "why": "Newest open Qwen (Dec 2026, Apache 2.0): 35B with 3B active, 1M context, "
                                        "reads pictures - a 37 GB download that needs a big workstation"},
    "qwen3-coder": {"tag": "30b", "size_gb": 18.56, "caps": {TOOLS}, "kind": "chat", "verdict": "large",
                    "why": "Needs a 24 GB GPU"},
    "gemma3": {"tag": "4b", "size_gb": 3.35, "caps": {VISION}, "kind": "chat", "verdict": "no_tools",
               "why": "No tool calling - cannot use the calculator, clock or files"},
    "gemma2": {"tag": "2b", "size_gb": 1.63, "caps": set(), "kind": "chat", "verdict": "no_tools",
               "why": "No tool calling - plain chat only"},
    "llama3": {"tag": "8b", "size_gb": 4.66, "caps": set(), "kind": "chat", "verdict": "no_tools",
               "why": "No tool calling, and bigger than a 4 GB GPU"},
    "phi3": {"tag": "mini", "size_gb": 2.18, "caps": set(), "kind": "chat", "verdict": "no_tools",
             "why": "No tool calling - plain chat only"},
    "llava": {"tag": "7b", "size_gb": 4.73, "caps": {VISION}, "kind": "chat", "verdict": "no_tools",
              "why": "Pictures only, no tool calling; qwen3.5 does both"},
    "nomic-embed-text": {"tag": "latest", "size_gb": 0.27, "caps": {EMBEDDING}, "kind": "embedding",
                         "verdict": "embedding", "why": "Not a chat model: turns text into numbers for search"},
    "mxbai-embed-large": {"tag": "latest", "size_gb": 0.67, "caps": {EMBEDDING}, "kind": "embedding",
                          "verdict": "embedding", "why": "Not a chat model: turns text into numbers for search"},
    "bge-m3": {"tag": "latest", "size_gb": 1.16, "caps": {EMBEDDING}, "kind": "embedding", "verdict": "embedding",
               "why": "Not a chat model: multilingual text embeddings for search"},
}

OPENAI_ORDER = ["gpt-6-luna", "gpt-4o-mini", "gpt-5.4-nano", "gpt-5.6-luna", "gpt-4.1-nano", "gpt-5-nano",
                "gpt-4.1-mini", "gpt-5-mini", "gpt-5.4-mini", "gpt-6.1-terra"]     # recommendation order
OLLAMA_ORDER = ["qwen3", "qwen3.5", "llama3.2", "qwen2.5", "qwen2.5-coder", "deepseek-r1"]
VERDICT_TEXT = {"recommended": "⭐ Recommended", "good": "Good", "slow": "Slow (thinking)", "upgrade": "Better quality", "costly": "Expensive",
                "weak": "Weak", "large": "Too big for this GPU", "no_tools": "Tools off",
                "embedding": "Not for chat"}
CONTEXT_OVERHEAD_GB = 0.8                          # GPU memory for the conversation itself + the desktop

_hardware_cache = {"value": None, "time": 0.0}
_hardware_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Looking models up
# ---------------------------------------------------------------------------
def split_ollama(name):
    """
    Split an Ollama model name into family and tag.

    Inputs:
        name (str): E.g. "qwen3:4b", "qwen3", "glm-ocr:latest".

    Returns:
        tuple[str, str | None]: (family, tag or None)
    """
    text = str(name or "").strip().lower()
    family, _, tag = text.partition(":")
    return family, (tag or None)


def openai_info(model):
    """
    The catalogue entry of an OpenAI model (also for dated versions such as "gpt-4o-mini-2024-07-18").

    Inputs:
        model (str): The model id.

    Returns:
        dict | None: The entry plus "name", or None for unknown models.
    """
    name = str(model or "").strip()
    entry = OPENAI_MODELS.get(name)
    if entry is None:
        matches = [key for key in OPENAI_MODELS if name.startswith(key + "-")]
        if not matches:
            return None
        name = max(matches, key=len)
        entry = OPENAI_MODELS[name]
    return dict(entry, name=name)


def ollama_info(name):
    """
    The catalogue entry of an Ollama model family.

    Inputs:
        name (str): E.g. "qwen3:4b" or "qwen3".

    Returns:
        dict | None: The entry plus "family" and "full_name" (family:tag), or None for unknown families.
    """
    family, tag = split_ollama(name)
    entry = OLLAMA_MODELS.get(family)
    if entry is None:
        return None
    return dict(entry, family=family, full_name=f"{family}:{tag or entry['tag']}",
                caps=set(entry["caps"]), recommended_tag=entry["tag"], same_size=(tag in (None, entry["tag"])))


# ---------------------------------------------------------------------------
# Prices and request settings
# ---------------------------------------------------------------------------
def _price_overrides():
    """
    Prices from MODEL_PRICES_JSON (when OpenAI changes them before this file is updated).

    Inputs:
        None.

    Returns:
        dict: model -> (input, output) per 1M tokens (empty when not set or invalid).
    """
    raw = (os.environ.get("MODEL_PRICES_JSON") or "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return {str(k): (float(v[0]), float(v[1])) for k, v in data.items()
                if isinstance(v, (list, tuple)) and len(v) >= 2}
    except (ValueError, TypeError, IndexError):
        return {}


def price(model):
    """
    The price of an OpenAI model per 1 million tokens.

    Inputs:
        model (str): The model id.

    Returns:
        tuple[float, float] | None: (input, output) dollars, or None when unknown.
    """
    overrides = _price_overrides()
    if model in overrides:
        return overrides[model]
    info = openai_info(model)
    if info is None:
        return None
    return overrides.get(info["name"]) or (info["input"], info["output"])


def estimate_cost(model, input_tokens, output_tokens, provider="openai"):
    """
    The estimated cost of one AI call in US dollars.

    Inputs:
        model (str):         The model.
        input_tokens (int):  Prompt tokens.
        output_tokens (int): Completion tokens.
        provider (str):      "openai", "ollama", ...

    Returns:
        float | None: Dollars (0.0 for local models), or None when the price is unknown.
    """
    if provider in ("ollama", "local"):
        return 0.0
    if provider in CLOUD_PROVIDERS:
        info = cloud_info(provider, model)
        if info is None or info["input"] is None:
            return None
        prices = (info["input"], info["output"])
        return round(int(input_tokens or 0) / 1e6 * prices[0] + int(output_tokens or 0) / 1e6 * prices[1], 8)
    prices = price(model)
    if prices is None:
        return None
    try:
        return round(int(input_tokens or 0) / 1e6 * prices[0] + int(output_tokens or 0) / 1e6 * prices[1], 8)
    except (TypeError, ValueError):
        return None


def answer_cost(model):
    """
    The estimated cost of a typical answer (TYPICAL_INPUT in, TYPICAL_OUTPUT out).

    Inputs:
        model (str): The OpenAI model id.

    Returns:
        float | None: Dollars, or None when the price is unknown.
    """
    return estimate_cost(model, TYPICAL_INPUT, TYPICAL_OUTPUT)


def api_mode(model):
    """
    How the model must be called so that tools work.

    Inputs:
        model (str): The OpenAI model id.

    Returns:
        str: "chat", "chat_no_reason" or "responses" ("chat" for unknown models).
    """
    info = openai_info(model)
    return info["api"] if info else "chat"


def request_options(model):
    """
    Extra settings a Chat Completions request needs for this model.

    Inputs:
        model (str): The OpenAI model id.

    Returns:
        dict: E.g. {"reasoning_effort": "none"} for Luna / Terra models, else {}.
    """
    return {"reasoning_effort": "none"} if api_mode(model) == "chat_no_reason" else {}


# Notes for installed tags that are not the catalogue's recommended size (shown in pickers)
TAG_NOTES = {"qwen3:4b": "Thinking edition: correct but slow (writes hundreds of hidden 'thinking' words); "
                         "qwen3:4b-instruct answers about 25x faster",
             "qwen3:latest": "Thinking edition: correct but slow; qwen3:4b-instruct is much faster"}


def local_request_options(model):
    """
    Extra settings for a request to a LOCAL (Ollama) model: switch hidden "thinking" off where the model allows it.

    Measured on a GTX 1650: qwen3.5:4b answers "17% of 2340" in 2.4 s with thinking off, 151 s with it on.
    Models whose thinking cannot be switched off (e.g. the thinking edition qwen3:4b) get nothing extra -
    they would only move their thinking into the answer. LOCAL_THINKING=on keeps thinking for every model.

    Inputs:
        model (str): The local model, e.g. "qwen3.5:4b".

    Returns:
        dict: {"reasoning_effort": "none"} or {}.
    """
    if (os.environ.get("LOCAL_THINKING") or "").strip().lower() in ("1", "on", "true", "yes"):
        return {}
    info = ollama_info(model)
    return {"reasoning_effort": "none"} if info and info.get("think_off") else {}


def is_premium(model, provider="openai"):
    """
    Whether a model is expensive (only admins may pick it unless an admin allows it).

    Inputs:
        model (str):    The model id.
        provider (str): "openai" or a CLOUD_PROVIDERS key.

    Returns:
        bool: True for premium models; unknown models count as premium (to be safe), except OpenRouter's free
              ":free" models.
    """
    if provider in CLOUD_PROVIDERS:
        if provider == "openrouter" and str(model).endswith(":free"):
            return False
        info = cloud_info(provider, model)
        return True if info is None else info["tier"] == "premium"
    info = openai_info(model)
    return True if info is None else info["tier"] == "premium"


def _bare(model_id):
    """A model id without Gemini's "models/" prefix. Inputs: model_id (str). Returns: str."""
    text = str(model_id or "")
    return text[len("models/"):] if text.startswith("models/") else text


def cloud_info(provider, model):
    """
    What the catalogue knows about a model of another cloud provider.

    Inputs:
        provider (str): A CLOUD_PROVIDERS key.
        model (str):    The model id.

    Returns:
        dict | None: {"name", "provider", "input", "output", "tier", "verdict", "why", "free"} or None.
    """
    entry = CLOUD_MODELS.get(provider, {}).get(_bare(model))
    if entry is None and provider == "openrouter" and str(model).endswith(":free"):
        entry = {"input": 0.0, "output": 0.0, "tier": "budget", "verdict": "good", "free": True,
                 "why": "OpenRouter free model (rate limits; free models come and go)"}
    if entry is None:
        return None
    return dict(entry, name=_bare(model), provider=provider, free=bool(entry.get("free")))


def cloud_choices(provider, ids=None):
    """
    The models of another cloud provider a person can pick, best first.

    Inputs:
        provider (str):          A CLOUD_PROVIDERS key.
        ids (list | None):       The model ids the account can use (from the provider's listing; None = unknown).

    Returns:
        list[dict]: {"name", "verdict", "free", "why", "known"} - catalogue models the account has first, then (for
                    OpenRouter) its free models, then other chat models from the listing (at most 12 in all).
    """
    listed = [_bare(i) for i in (ids or [])]
    rows = []
    for name, info in CLOUD_MODELS.get(provider, {}).items():
        if ids is None or name in listed:
            rows.append({"name": name, "verdict": info["verdict"], "free": bool(info.get("free")), "why": info["why"],
                         "known": True})
    if provider == "openrouter":
        for name in sorted(n for n in listed if n.endswith(":free"))[:12]:
            rows.append({"name": name, "verdict": "good", "free": True, "known": False,
                         "why": "OpenRouter free model (rate limits; free models come and go)"})
    elif ids:
        known = {r["name"] for r in rows}
        for name in listed:
            if name not in known and not _NOT_CHAT.search(name) and len(rows) < 12:
                rows.append({"name": name, "verdict": "unknown", "free": False, "known": False,
                             "why": "Listed by the provider (not in this catalogue: price unknown)"})
    order = {"recommended": 0, "good": 1, "unknown": 2}
    return sorted(rows, key=lambda r: (order.get(r["verdict"], 3), not r["free"]))[:12]


def choose_cloud_model(provider, ids=None, preferred=None):
    """
    The model a cloud provider starts with: the one asked for (when the account has it), else the catalogue's
    recommended model, else the first usable model in the listing.

    Inputs:
        provider (str):         A CLOUD_PROVIDERS key.
        ids (list | None):      The account's model ids (None = unknown: trust the catalogue).
        preferred (str | None): GEMINI_MODEL / ANTHROPIC_MODEL ... from the settings.

    Returns:
        str | None: The model id, or None when the account has none of them.
    """
    listed = [_bare(i) for i in (ids or [])]
    if preferred and (ids is None or _bare(preferred) in listed or not listed):
        return _bare(preferred)
    choices = cloud_choices(provider, ids)
    return choices[0]["name"] if choices else None


# ---------------------------------------------------------------------------
# This computer
# ---------------------------------------------------------------------------
def _ram_gb():
    """
    Total memory of this computer.

    Inputs:
        None.

    Returns:
        float | None: Gigabytes, or None when unknown.
    """
    try:
        if platform.system() == "Windows":
            import ctypes

            class MemoryStatus(ctypes.Structure):
                """
                The Windows MEMORYSTATUSEX structure.

                Inputs (constructor):
                    None.

                Output:
                    A structure filled by GlobalMemoryStatusEx.
                """
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("free", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                            ("page_free", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                            ("virtual_free", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]

            status = MemoryStatus()
            status.length = ctypes.sizeof(MemoryStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return round(status.total / 1024 ** 3, 1)
            return None
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024 ** 3, 1)
    except (OSError, ValueError, AttributeError):
        return None


def _gpu():
    """
    The NVIDIA GPU and its memory (via nvidia-smi).

    Inputs:
        None.

    Returns:
        tuple[str | None, float | None]: (GPU name, memory in GB), or (None, None) without an NVIDIA GPU.
    """
    program = shutil.which("nvidia-smi")
    if not program:
        return None, None
    try:
        output = subprocess.run([program, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=10).stdout
        first = output.strip().splitlines()[0]
        name, memory = [part.strip() for part in first.split(",")[:2]]
        return name, round(float(memory) / 1024, 1)
    except (OSError, subprocess.SubprocessError, IndexError, ValueError):
        return None, None


def ollama_models_folder():
    """
    Where Ollama keeps downloaded models (OLLAMA_MODELS, or ~/.ollama/models).

    Inputs:
        None.

    Returns:
        Path: The folder (it may not exist yet).
    """
    custom = (os.environ.get("OLLAMA_MODELS") or "").strip()
    return Path(custom) if custom else Path.home() / ".ollama" / "models"


def detect_hardware(refresh=False):
    """
    This computer's GPU, memory and free disk space (remembered for 10 minutes).

    Inputs:
        refresh (bool): Measure again now.

    Returns:
        dict: {"gpu": str | None, "vram_gb": float | None, "ram_gb": float | None,
               "disk_free_gb": float | None, "models_folder": str}
    """
    with _hardware_lock:
        cached = _hardware_cache["value"]
        if cached and not refresh and time.time() - _hardware_cache["time"] < 600:
            return dict(cached)
        gpu, vram = _gpu()
        folder = ollama_models_folder()
        probe = folder
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        try:
            free = round(shutil.disk_usage(probe).free / 1024 ** 3, 1)
        except OSError:
            free = None
        value = {"gpu": gpu, "vram_gb": vram, "ram_gb": _ram_gb(), "disk_free_gb": free, "models_folder": str(folder)}
        _hardware_cache.update(value=value, time=time.time())
        return dict(value)


def fit(name, hardware=None, size_gb=None):
    """
    Whether a local model fits this computer.

    Inputs:
        name (str):              The Ollama model, e.g. "qwen3:4b".
        hardware (dict | None):  detect_hardware() result (None = measure).
        size_gb (float | None):  The download size, when known (default: the catalogue size).

    Returns:
        str: "gpu" (fits the GPU - fast), "partly" (partly on the CPU - slower), "cpu" (CPU only - slow),
             "too_big" (not enough memory) or "unknown".
    """
    hardware = hardware or detect_hardware()
    info = ollama_info(name)
    size = size_gb if size_gb is not None else (info["size_gb"] if info and info["same_size"] else None)
    if size is None:
        return "unknown"
    vram, ram = hardware.get("vram_gb"), hardware.get("ram_gb")
    if vram and size + CONTEXT_OVERHEAD_GB <= vram:
        return "gpu"
    if vram and size <= vram * 1.25:
        return "partly"
    if ram and size + 2 <= ram * 0.75:
        return "cpu"
    return "too_big" if ram else "unknown"


FIT_TEXT = {"gpu": "fits the GPU", "partly": "partly on the CPU – slower", "cpu": "CPU only – slow",
            "too_big": "not enough memory", "unknown": "size unknown"}


# ---------------------------------------------------------------------------
# Pickers and recommendations
# ---------------------------------------------------------------------------
def openai_choices(available_ids=None):
    """
    All OpenAI models for a picker, best recommendation first, with availability marked.

    Inputs:
        available_ids (iterable[str] | None): Models the account can use (None = unknown, all treated as available).

    Returns:
        list[dict]: {"name", "available", "verdict", "why", "input", "output", "answer_cost", "api", "premium"}
    """
    ids = None if available_ids is None else set(available_ids)
    rows = []
    for name, entry in OPENAI_MODELS.items():
        rows.append({"name": name, "available": ids is None or name in ids, "verdict": entry["verdict"],
                     "why": entry["why"], "input": entry["input"], "output": entry["output"],
                     "answer_cost": answer_cost(name), "api": entry["api"], "premium": entry["tier"] == "premium"})
    rank = {name: index for index, name in enumerate(OPENAI_ORDER)}
    rows.sort(key=lambda r: (not r["available"], rank.get(r["name"], 99), r["answer_cost"] or 99))
    return rows


def ollama_choices(installed=(), hardware=None):
    """
    All Ollama model families for a picker, best recommendation first.

    Inputs:
        installed (iterable[str]): Installed model names, e.g. ["qwen3:4b"].
        hardware (dict | None):    detect_hardware() result (None = measure).

    Returns:
        list[dict]: {"name" (family:tag), "family", "installed", "size_gb", "caps", "verdict", "why", "fit",
                     "usable" (can run the tool loop)}
    """
    hardware = hardware or detect_hardware()
    have = {str(n).lower() for n in installed or ()}
    have |= {n + ":latest" for n in list(have) if ":" not in n}
    rows = []
    for family, entry in OLLAMA_MODELS.items():
        full = f"{family}:{entry['tag']}"
        rows.append({"name": full, "family": family, "installed": full in have, "size_gb": entry["size_gb"],
                     "caps": sorted(entry["caps"]), "verdict": entry["verdict"], "why": entry["why"],
                     "fit": fit(full, hardware), "usable": TOOLS in entry["caps"] and entry["kind"] == "chat"})
    for name in sorted(have):                        # installed models that are not in the catalogue
        family, tag = split_ollama(name)
        if family not in OLLAMA_MODELS and not name.endswith(":latest") or (
                family in OLLAMA_MODELS and tag not in (OLLAMA_MODELS[family]["tag"], "latest")):
            if any(r["name"] == name for r in rows):
                continue
            info = OLLAMA_MODELS.get(family, {})
            rows.append({"name": name, "family": family, "installed": True, "size_gb": None,
                         "caps": sorted(info.get("caps", set())), "verdict": "slow" if name in TAG_NOTES else
                         ("good" if info.get("verdict") == "recommended" else info.get("verdict", "good")),
                         "why": TAG_NOTES.get(name, "Installed on this computer"), "fit": "unknown",
                         "usable": TOOLS in info.get("caps", {TOOLS}) and info.get("kind", "chat") == "chat"})
    rank = {family: index for index, family in enumerate(OLLAMA_ORDER)}
    fit_rank = {"gpu": 0, "partly": 1, "unknown": 2, "cpu": 3, "too_big": 4}
    rows.sort(key=lambda r: (not r["usable"], rank.get(r["family"], 50), fit_rank.get(r["fit"], 5),
                             not r["installed"]))
    return rows


def recommend_openai(available_ids=None, allowed=None):
    """
    The recommended OpenAI model: the first in OPENAI_ORDER that the account has (and is allowed).

    Inputs:
        available_ids (iterable[str] | None): Models the account can use (None = assume all).
        allowed (iterable[str] | None):       Models users may pick (None = all).

    Returns:
        str | None: The model id, or None when none of the candidates is available.
    """
    ids = None if available_ids is None else set(available_ids)
    permitted = None if allowed is None else set(allowed)
    for name in OPENAI_ORDER:
        if (ids is None or name in ids) and (permitted is None or name in permitted):
            return name
    return None


def recommend_ollama(installed=(), hardware=None):
    """
    The recommended local chat model for this computer (installed ones are preferred when equally good).

    Inputs:
        installed (iterable[str]): Installed model names.
        hardware (dict | None):    detect_hardware() result (None = measure).

    Returns:
        str: E.g. "qwen3:4b".
    """
    hardware = hardware or detect_hardware()
    rows = [r for r in ollama_choices(installed, hardware) if r["usable"] and r["family"] in OLLAMA_ORDER]
    for wanted_fit in ("gpu", "partly", "cpu", "unknown"):
        candidates = [r for r in rows if r["fit"] == wanted_fit]
        if candidates:
            rank = {family: index for index, family in enumerate(OLLAMA_ORDER)}
            candidates.sort(key=lambda r: (rank.get(r["family"], 50), not r["installed"]))
            return candidates[0]["name"]
    return "qwen3:4b"


def recommend_picture_model(installed=(), hardware=None):
    """
    The recommended local model for describing pictures (vision).

    Inputs:
        installed (iterable[str]): Installed model names.
        hardware (dict | None):    detect_hardware() result (None = measure).

    Returns:
        str: "qwen3.5:4b" when it fits, otherwise a smaller vision model.
    """
    hardware = hardware or detect_hardware()
    for name in ("qwen3.5:4b", "glm-ocr:latest", "gemma3:4b"):
        if fit(name, hardware) in ("gpu", "partly"):
            return name
    return "qwen3.5:4b"


def label(provider, name, available=True, installed=None, hardware=None, recommended=None):
    """
    One readable line for a model picker.

    Inputs:
        provider (str):            "openai", "ollama" or a CLOUD_PROVIDERS key.
        name (str):                The model.
        available (bool):          OpenAI: whether the account has it.
        installed (bool | None):   Ollama: whether it is downloaded.
        hardware (dict | None):    detect_hardware() result (Ollama only).
        recommended (str | None):  The recommended model (gets a star).

    Returns:
        str: E.g. "gpt-6-luna · ⭐ Recommended · ≈ $0.0004 per answer".
    """
    if provider == "openai":
        info = openai_info(name)
        if info is None:
            return f"{name} · price unknown"
        verdict = "⭐ Recommended" if name == recommended else VERDICT_TEXT.get(
            "good" if info["verdict"] == "recommended" and recommended else info["verdict"], "")
        cost = answer_cost(name)
        text = f"{name} · {verdict} · ≈ ${cost:.4f} per answer" if cost is not None else f"{name} · {verdict}"
        return text + ("" if available else " · not on this account")
    if provider in CLOUD_PROVIDERS:
        info = cloud_info(provider, name)
        if info is None:
            return f"{name} · price unknown"
        star = "⭐ Recommended" if name == recommended else VERDICT_TEXT.get(
            "good" if info["verdict"] == "recommended" else info["verdict"], "")
        if info["free"]:
            money = "free tier"
        elif info["input"] is None:
            money = "billing needed"
        else:
            cost = (TYPICAL_INPUT * info["input"] + TYPICAL_OUTPUT * info["output"]) / 1e6
            money = f"≈ ${cost:.4f} per answer"
        return " · ".join(p for p in (name, star, money) if p)
    info = ollama_info(name)
    if info is None:
        return f"{name} · installed" if installed else name
    if name in TAG_NOTES:
        return f"{name} · Slow (thinking) · {'✓ installed' if installed else '⬇ download'}"
    where = fit(name, hardware) if info["kind"] != "embedding" else None
    verdict_key = "good" if info["verdict"] == "large" and where == "gpu" else info["verdict"]   # a big GPU
    if verdict_key == "recommended" and recommended and name != recommended:
        verdict_key = "good"                   # only ONE star: the model recommended for this computer
    verdict = "⭐ Recommended" if name == recommended else VERDICT_TEXT.get(verdict_key, "")
    parts = [name, verdict, f"{info['size_gb']:.1f} GB" if info["same_size"] else ""]
    parts.append("✓ installed" if installed else "⬇ download")
    if where:
        parts.append(FIT_TEXT.get(where, ""))
    return " · ".join(part for part in parts if part)


def is_chat_model(provider, name):
    """
    Whether a model can be used as the assistant (chat + tools).

    Inputs:
        provider (str): "openai" or "ollama".
        name (str):     The model.

    Returns:
        bool: True when it can run the assistant's tool loop.
    """
    if provider == "openai":
        return True
    info = ollama_info(name)
    if info is None:
        return True                                  # unknown local models: let the user try
    return TOOLS in info["caps"] and info["kind"] == "chat"        # OCR / embedding models are helpers only


def clean_model_name(name):
    """
    Check a model name typed by a user (letters, digits, ".", "-", "_", ":" and "/" only).

    Inputs:
        name (str): The name.

    Returns:
        str: The trimmed name, or "" when it is not a plausible model name.
    """
    text = str(name or "").strip()
    return text if re.fullmatch(r"[A-Za-z0-9._:/\-]{1,80}", text) else ""
