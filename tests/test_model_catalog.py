"""
tests/test_model_catalog.py

Tests for the AI model catalogue (toolbox/model_catalog.py):
  - all 20 OpenAI and 20 Ollama models from the user's list are in the catalogue
  - official prices, the cost of a typical answer, price overrides (MODEL_PRICES_JSON), dated model ids
  - how each model must be called (chat / reasoning_effort none / Responses API) and premium flags
  - fit on different computers (4 GB GPU, 24 GB GPU, no GPU), recommendations and picker order
  - picker labels, installed-model handling, chat-model checks, safe model names
  - the database's cost estimate uses the catalogue prices

How to run (from any folder):  python tests/test_model_catalog.py
It needs no network and no AI model and prints "FAILURES: 0" when everything passes.
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import os
import sys

sys.path.insert(0, PROJECT_ROOT)
os.environ.pop("MODEL_PRICES_JSON", None)
from toolbox import database, model_catalog as mc

fails = 0
SMALL = {"gpu": "GTX 1650", "vram_gb": 4.0, "ram_gb": 15.8, "disk_free_gb": 57.9, "models_folder": "x"}
BIG = {"gpu": "RTX 4090", "vram_gb": 24.0, "ram_gb": 64.0, "disk_free_gb": 500.0, "models_folder": "x"}
NO_GPU = {"gpu": None, "vram_gb": None, "ram_gb": 8.0, "disk_free_gb": 100.0, "models_folder": "x"}
USER_OPENAI = ["gpt-5-nano", "gpt-4.1-nano", "gpt-6-luna", "gpt-4o-mini", "gpt-5.6-luna", "gpt-5.4-nano", "gpt-5-mini",
               "gpt-5.4-mini", "gpt-6.1-terra", "gpt-5", "gpt-5.1", "gpt-5.2", "gpt-5.3-codex", "gpt-6.2-sol",
               "gpt-5.6-terra", "gpt-5.4", "gpt-5.6-sol", "gpt-6.3-astra", "gpt-6-astra", "gpt-5.4-pro"]
USER_OLLAMA = ["llama3.1", "nomic-embed-text", "deepseek-r1", "llama3.2", "qwen2.5", "qwen3", "gemma3", "gemma2",
               "mistral", "gemma4", "qwen3.5", "llama3", "qwen2.5-coder", "phi3", "mxbai-embed-large", "gpt-oss",
               "llava", "qwen3-coder", "bge-m3", "glm-ocr"]
ACCOUNT = [m for m in USER_OPENAI if m not in ("gpt-5-nano", "gpt-4.1-nano", "gpt-5-mini", "gpt-5")]


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str): name of the check, printed if it fails
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


try:
    # ---------------- the user's lists are complete ----------------
    check("all 20 OpenAI models", [m for m in USER_OPENAI if mc.openai_info(m) is None], [])
    check("all 20 Ollama models", [m for m in USER_OLLAMA if mc.ollama_info(m) is None], [])

    # ---------------- prices ----------------
    check("luna price (official)", mc.price("gpt-6-luna"), (0.10, 0.50))
    check("5.4-nano price (official)", mc.price("gpt-5.4-nano"), (0.20, 1.25))
    check("dated id uses its family price", mc.price("gpt-4o-mini-2024-07-18"), (0.15, 0.60))
    check("unknown model has no price", mc.price("gpt-99-imaginary"), None)
    check("typical luna answer", mc.answer_cost("gpt-6-luna"), 0.0004)
    check("typical 4o-mini answer", mc.answer_cost("gpt-4o-mini"), 0.00057)
    check("local models are free", mc.estimate_cost("qwen3:4b", 10_000, 1_000, "ollama"), 0.0)
    check("bad token counts", mc.estimate_cost("gpt-6-luna", "lots", 1), None)
    check("luna is the cheapest model", min(mc.OPENAI_MODELS, key=lambda m: mc.answer_cost(m) or 99) in
          ("gpt-6-luna", "gpt-5-nano"), True)
    os.environ["MODEL_PRICES_JSON"] = '{"gpt-6-luna": [0.05, 0.25], "my-model": [1, 2]}'
    check("price override", mc.price("gpt-6-luna"), (0.05, 0.25))
    check("override for an unknown model", mc.price("my-model"), (1.0, 2.0))
    os.environ["MODEL_PRICES_JSON"] = "not json"
    check("broken override ignored", mc.price("gpt-6-luna"), (0.10, 0.50))
    os.environ.pop("MODEL_PRICES_JSON")
    check("database uses catalogue prices", database.estimate_cost("gpt-6-luna", 1_000_000, 1_000_000), 0.6)
    check("database still knows older models", database.estimate_cost("gpt-4o", 1_000_000, 0), 2.5)

    # ---------------- how to call each model (measured) ----------------
    no_reason = ["gpt-6-luna", "gpt-5.6-luna", "gpt-6.1-terra", "gpt-5.6-terra", "gpt-5.6-sol"]
    responses = ["gpt-6.2-sol", "gpt-6-astra", "gpt-6.3-astra", "gpt-5.3-codex", "gpt-5.4-pro"]
    check("reasoning_effort none models", [m for m in USER_OPENAI if mc.api_mode(m) == "chat_no_reason"], no_reason)
    check("Responses API models", sorted(m for m in USER_OPENAI if mc.api_mode(m) == "responses"), sorted(responses))
    check("luna request options", mc.request_options("gpt-6-luna"), {"reasoning_effort": "none"})
    check("4o-mini needs nothing", mc.request_options("gpt-4o-mini"), {})
    check("unknown model: plain chat", mc.api_mode("my-model"), "chat")
    check("premium models", all(mc.is_premium(m) for m in ("gpt-5.4", "gpt-6.3-astra", "gpt-5.4-pro")), True)
    check("budget models are not premium", any(mc.is_premium(m) for m in ("gpt-6-luna", "gpt-4o-mini")), False)
    check("unknown models count as premium", mc.is_premium("gpt-99"), True)

    # ---------------- fit on different computers ----------------
    check("qwen3:4b-instruct on 4 GB", mc.fit("qwen3:4b-instruct", SMALL), "gpu")
    check("qwen3.5:4b on 4 GB is tight", mc.fit("qwen3.5:4b", SMALL), "partly")
    check("gemma4 on 4 GB", mc.fit("gemma4:e2b", SMALL), "partly")
    check("gpt-oss on 16 GB RAM", mc.fit("gpt-oss:20b", SMALL), "too_big")
    check("gpt-oss on a big GPU", mc.fit("gpt-oss:20b", BIG), "gpu")
    check("no GPU: CPU only", mc.fit("qwen3:4b-instruct", NO_GPU), "cpu")
    check("other tag: size unknown", mc.fit("qwen3:32b", SMALL), "unknown")
    check("explicit size", mc.fit("anything", SMALL, size_gb=1.0), "gpu")

    # ---------------- recommendations ----------------
    check("recommended OpenAI model", mc.recommend_openai(ACCOUNT), "gpt-6-luna")
    check("without luna", mc.recommend_openai([m for m in ACCOUNT if m != "gpt-6-luna"]), "gpt-4o-mini")
    check("only allowed models", mc.recommend_openai(ACCOUNT, allowed=["gpt-5.4-nano"]), "gpt-5.4-nano")
    check("nothing available", mc.recommend_openai(["gpt-6-astra"]), None)
    check("recommended local model (4 GB)", mc.recommend_ollama(["qwen3:4b"], SMALL), "qwen3:4b-instruct")
    check("recommended local model (no GPU)", mc.recommend_ollama([], NO_GPU), "qwen3:4b-instruct")
    check("picture model (4 GB)", mc.recommend_picture_model([], SMALL), "qwen3.5:4b")

    # ---------------- picker order and contents ----------------
    rows = mc.openai_choices(ACCOUNT)
    check("best OpenAI choice first", rows[0]["name"], "gpt-6-luna")
    check("unavailable models last", [r["available"] for r in rows][-4:], [False] * 4)
    check("unknown account: all available", all(r["available"] for r in mc.openai_choices(None)), True)
    local = mc.ollama_choices(["qwen3:4b", "my-custom:7b"], SMALL)
    names = [r["name"] for r in local]
    check("best local choice first", names[0], "qwen3:4b-instruct")
    check("installed marked", next(r for r in local if r["name"] == "qwen3:4b")["installed"], True)
    check("custom installed model listed", "my-custom:7b" in names, True)
    check("embeddings not usable for chat", next(r for r in local if r["family"] == "bge-m3")["usable"], False)
    check("no-tools models not usable", next(r for r in local if r["family"] == "gemma3")["usable"], False)
    check("unusable models last", all(not r["usable"] for r in local[names.index("gemma3:4b"):]), True)

    # ---------------- labels and checks ----------------
    check("openai label", mc.label("openai", "gpt-6-luna", recommended="gpt-6-luna"),
          "gpt-6-luna · ⭐ Recommended · ≈ $0.0004 per answer")
    check("unavailable label", mc.label("openai", "gpt-5", available=False).endswith("not on this account"), True)
    check("ollama label", mc.label("ollama", "qwen3.5:4b", installed=False, hardware=SMALL),
          "qwen3.5:4b · ⭐ Recommended · 3.3 GB · ⬇ download · partly on the CPU – slower")
    os.environ.pop("LOCAL_THINKING", None)
    check("thinking off where the model allows it", (mc.local_request_options("qwen3.5:4b"),
                                                     mc.local_request_options("qwen3:4b-instruct"),
                                                     mc.local_request_options("qwen3:4b")),
          ({"reasoning_effort": "none"}, {}, {}))
    os.environ["LOCAL_THINKING"] = "on"
    check("LOCAL_THINKING=on keeps thinking", mc.local_request_options("qwen3.5:4b"), {})
    os.environ.pop("LOCAL_THINKING")
    check("thinking edition labelled slow", mc.label("ollama", "qwen3:4b", installed=True),
          "qwen3:4b · Slow (thinking) · ✓ installed")
    slow = next(r for r in mc.ollama_choices(["qwen3:4b"], SMALL) if r["name"] == "qwen3:4b")
    check("thinking edition explained", (slow["verdict"], "25x faster" in slow["why"]), ("slow", True))
    check("only one star when a recommendation is given",
          "⭐" in mc.label("ollama", "qwen3.5:4b", hardware=SMALL, recommended="qwen3:4b"), False)
    check("OCR model is a helper, not the assistant", (mc.is_chat_model("ollama", "glm-ocr"),
          next(r for r in mc.ollama_choices([], SMALL) if r["family"] == "glm-ocr")["usable"]), (False, False))
    check("big model on a big GPU is not 'too big'", "Too big" in mc.label("ollama", "gpt-oss:20b", hardware=BIG), False)
    check("chat models", (mc.is_chat_model("ollama", "qwen3"), mc.is_chat_model("ollama", "nomic-embed-text"),
                          mc.is_chat_model("ollama", "phi3"), mc.is_chat_model("openai", "gpt-6-luna")),
          (True, False, False, True))
    check("model names checked", (mc.clean_model_name(" qwen3:4b "), mc.clean_model_name("x; rm -rf /"),
                                  mc.clean_model_name("")), ("qwen3:4b", "", ""))
    check("family and tag", (mc.split_ollama("Qwen3:4B"), mc.split_ollama("qwen3")), (("qwen3", "4b"), ("qwen3", None)))
    hardware = mc.detect_hardware()
    check("hardware keys", sorted(hardware), ["disk_free_gb", "gpu", "models_folder", "ram_gb", "vram_gb"])
    check("hardware remembered", mc.detect_hardware() == hardware, True)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
