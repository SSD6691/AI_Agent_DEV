"""
tests/live/live_model_switch.py

LIVE test of choosing OpenAI models (uses your OPENAI_API_KEY from .env; costs a few US cents).

For each model it runs the assistant's real two-step tool loop through ai_provider.ProviderChain:
  1. the model asks for the calculator tool,
  2. the tool result is sent back and the model answers with it.
It checks that every way of calling a model works:
  - Chat Completions as it is            (gpt-4o-mini, gpt-5.4-nano)
  - with reasoning_effort="none"           (gpt-6-luna, gpt-6.1-terra)
  - through the Responses API translator   (gpt-6.3-astra, gpt-6.2-sol, gpt-5.3-codex)
plus JSON mode (used by tool learning), switching the model while the chain runs, and the
self-repair for models the catalogue does not know (it is told nothing and must learn the fix).
gpt-5.4-pro is not called: it costs up to $180 per million output tokens.

How to run (from any folder):  python tests/live/live_model_switch.py
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the test runs from anywhere.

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

import json
import os
import sys
import time

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from dotenv import load_dotenv

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
from toolbox import ai_provider as ap, model_catalog as mc

fails = 0
TOOLS = [{"type": "function", "function": {
    "name": "calculate", "description": "Evaluate a maths expression exactly and return the number.",
    "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}}]


def check(label, got, expected):
    """
    Compare a result with the expected value; print it and count a failure when they differ.

    Inputs:
        label (str): name of the check
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
    print(f"   {'ok  ' if got == expected else 'FAIL'} {label}" + ("" if got == expected else f" -> got {got!r:.160}"))


def tool_loop(chain):
    """
    The assistant's two-step tool loop for one question.

    Inputs:
        chain (ProviderChain): The chain (its OpenAI model is already chosen).

    Returns:
        tuple[str, str, int]: (final answer, the expression the model sent, total tokens used)
    """
    history = [{"role": "system", "content": "You are a helpful assistant. Always use the calculate tool for "
                                              "arithmetic, then give the answer in one short sentence."},
               {"role": "user", "content": "What is 17% of 2340?"}]
    first = chain.chat.completions.create(model="x", messages=history, tools=TOOLS)
    message = first.choices[0].message
    calls = message.tool_calls or []
    expression = json.loads(calls[0].function.arguments).get("expression", "") if calls else ""
    if calls:
        history.append({"role": "assistant", "content": message.content or "", "tool_calls": [
            {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in calls]})
        for call in calls:
            history.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps({"result": 397.8})})
        final = chain.chat.completions.create(model="x", messages=history, tools=TOOLS)
        answer = final.choices[0].message.content or ""
    else:
        answer = message.content or ""
    used = sum(entry["total_tokens"] for entry in chain.usage().values())
    return answer, expression, used


providers = [p for p in ap.load_providers() if p.name == "openai"]
if not providers:
    raise SystemExit("No OPENAI_API_KEY in .env - nothing to test live.")
chain = ap.ProviderChain(providers)
print("Default model chosen automatically:", ap.check_provider(chain.providers[0])["model"])
check("default is the recommended model", chain.model_of("openai"), "gpt-6-luna")

for model in ["gpt-6-luna", "gpt-4o-mini", "gpt-5.4-nano", "gpt-6.1-terra", "gpt-6.3-astra", "gpt-6.2-sol",
              "gpt-5.3-codex"]:
    chain.set_model("openai", model)
    before = sum(entry["total_tokens"] for entry in chain.usage().values())
    started = time.time()
    try:
        answer, expression, used = tool_loop(chain)
        cost = mc.estimate_cost(model, used - before, 0) or 0
        print(f"\n{model} ({mc.api_mode(model)}) {time.time() - started:.1f}s, {used - before} tokens: {answer[:90]!r}")
        check(f"{model}: asked for the calculator", bool(expression), True)
        check(f"{model}: answer uses the result", "397.8" in answer, True)
    except Exception as error:
        check(f"{model}: tool loop", f"{type(error).__name__}: {ap.mask_secrets(str(error))[:200]}", "works")

print("\nJSON mode (tool learning):")
for model in ["gpt-6-luna", "gpt-6.3-astra"]:
    chain.set_model("openai", model)
    try:
        response = chain.chat.completions.create(model="x", messages=[
            {"role": "system", "content": "Reply with a JSON object only."},
            {"role": "user", "content": 'Give {"answer": 2+2} as JSON.'}], response_format={"type": "json_object"})
        check(f"{model}: valid JSON", json.loads(response.choices[0].message.content).get("answer"), 4)
    except Exception as error:
        check(f"{model}: JSON mode", f"{type(error).__name__}: {ap.mask_secrets(str(error))[:200]}", "works")

print("\nSelf-repair (the catalogue pretends not to know these models):")
real_api_mode, real_options = mc.api_mode, mc.request_options
mc.api_mode = lambda model: "chat"
mc.request_options = lambda model: {}
ap.LEARNED.clear()
try:
    for model, expected in (("gpt-5.6-luna", {"reasoning_effort": "none"}), ("gpt-6.2-sol", "responses")):
        chain.set_model("openai", model)
        answer, expression, used = tool_loop(chain)
        learned = ap.LEARNED.get((chain.providers[0].base_url, model), {})
        got = learned.get("options") if isinstance(expected, dict) else learned.get("api")
        check(f"{model}: learned the fix by itself ({expected})", got, expected)
        check(f"{model}: then answered", "397.8" in answer, True)
finally:
    mc.api_mode, mc.request_options = real_api_mode, real_options

print("\nUsage this run:")
for entry in chain.usage().values():
    print(f"   {entry['label']}: {entry['requests']} requests, {entry['total_tokens']:,} tokens")
print(f"\nFAILURES: {fails}")
