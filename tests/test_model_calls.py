"""
tests/test_model_calls.py

Tests for calling each model the way it needs (toolbox/ai_provider.py), with fake clients - no network:
  - the settings each model gets (reasoning_effort="none" for Luna/Terra, nothing for others,
    nothing for Ollama), and which models go through the Responses API
  - the Responses translator: system/user/assistant/tool-call/tool-result messages, images, tools,
    JSON mode and token limits; answers (text, tool calls, token counts incl. reasoning) translated back
  - self-repair with OpenAI's real error messages: reasoning_effort none, "use /v1/responses",
    "does not support 'none'", max_tokens -> max_completion_tokens, unsupported temperature;
    fixes are remembered; unrelated errors are not "repaired"
  - the chain: a Responses model answers a full tool loop; a repair happens once then is remembered;
    set_model / model_of; a client without the Responses API gives a clear error
  - the default OpenAI model is the recommended one (gpt-6-luna) when the account has it

How to run (from any folder):  python tests/test_model_calls.py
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

import os as _os
_os.environ["ANUVADA_CACHE"] = "off"          # these checks test the translator itself, not the answer cache

import json
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
import httpx2 as httpx           # the HTTP library the openai package uses
import openai

from toolbox import ToolboxError, ai_provider as ap

fails = 0
REQUEST = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
TOOLS = [{"type": "function", "function": {"name": "calculate", "description": "Maths.",
                                           "parameters": {"type": "object", "properties": {"expression": {
                                               "type": "string"}}}}}]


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


def bad_request(message):
    """
    An OpenAI 400 error with a given message (like the real ones).

    Inputs:
        message (str): The error text.

    Returns:
        openai.BadRequestError: The error.
    """
    return openai.BadRequestError(message, response=httpx.Response(400, request=REQUEST), body=None)


def not_found(message):
    """
    An OpenAI 404 error with a given message.

    Inputs:
        message (str): The error text.

    Returns:
        openai.NotFoundError: The error.
    """
    return openai.NotFoundError(message, response=httpx.Response(404, request=REQUEST), body=None)


def provider(model, client, name="openai", url="https://api.openai.com/v1"):
    """
    A provider with a fake client.

    Inputs:
        model (str): The model.
        client (object): The fake client.
        name (str): Provider name.
        url (str): Server URL.

    Returns:
        ai_provider.Provider: The provider.
    """
    return ap.Provider(name, url, "test-key-not-real" if name == "openai" else "ollama", model, client=client)


class FakeOpenAI:
    """
    A fake OpenAI client with Chat Completions and the Responses API; it can refuse settings like OpenAI does.

    Inputs (constructor):
        refuse (callable | None): refuse(kind, kwargs) -> Exception to raise or None.

    Output:
        An object with .chat.completions.create and .responses.create that records every call in .calls.
    """

    def __init__(self, refuse=None):
        """
        Set up the fake endpoints.

        Inputs:
            refuse (callable | None): See the class description.

        Returns:
            None.
        """
        self.refuse, self.calls = refuse, []
        self.chat = NS(completions=NS(create=self.chat_create))
        self.responses = NS(create=self.responses_create)

    def chat_create(self, **kwargs):
        """
        Fake Chat Completions: a plain answer with usage.

        Inputs:
            **kwargs: The request.

        Returns:
            object: A chat completion.

        Raises:
            Exception: What refuse() returns.
        """
        self.calls.append(("chat", kwargs))
        problem = self.refuse("chat", kwargs) if self.refuse else None
        if problem:
            raise problem
        return NS(choices=[NS(message=NS(content="chat answer", tool_calls=None))],
                  usage=NS(prompt_tokens=10, completion_tokens=5, total_tokens=15))

    def responses_create(self, **kwargs):
        """
        Fake Responses API: a tool call first, then a text answer once a tool result is in the input.

        Inputs:
            **kwargs: The request.

        Returns:
            object: A Responses API result.

        Raises:
            Exception: What refuse() returns.
        """
        self.calls.append(("responses", kwargs))
        problem = self.refuse("responses", kwargs) if self.refuse else None
        if problem:
            raise problem
        has_result = any(isinstance(item, dict) and item.get("type") == "function_call_output"
                         for item in kwargs.get("input", []))
        if has_result:
            output = [NS(type="reasoning", summary=[]),
                      NS(type="message", content=[NS(type="output_text", text="17% of 2340 is 397.8.")])]
        else:
            output = [NS(type="function_call", call_id="call_1", id="fc_1", name="calculate",
                         arguments='{"expression": "0.17*2340"}')]
        return NS(output=output, model=kwargs.get("model"),
                  usage=NS(input_tokens=100, output_tokens=20, total_tokens=120,
                           output_tokens_details=NS(reasoning_tokens=7)))


try:
    ap.LEARNED.clear()

    # ---------------- settings per model ----------------
    luna = provider("gpt-6-luna", FakeOpenAI())
    check("luna gets reasoning_effort none", ap.request_settings(luna, {"tools": TOOLS})["reasoning_effort"], "none")
    check("caller's options kept", ap.request_settings(luna, {"tools": TOOLS})["tools"], TOOLS)
    check("4o-mini gets nothing extra", ap.request_settings(provider("gpt-4o-mini", FakeOpenAI()), {}), {})
    check("Ollama gets nothing extra", ap.request_settings(
        provider("qwen3:4b", FakeOpenAI(), "ollama", "http://localhost:11434/v1"), {}), {})
    check("local qwen3.5: thinking off (60x faster)", ap.request_settings(
        provider("qwen3.5:4b", FakeOpenAI(), "ollama", "http://localhost:11434/v1"), {}), {"reasoning_effort": "none"})
    check("astra uses Responses", ap.uses_responses(provider("gpt-6.3-astra", FakeOpenAI())), True)
    check("luna uses Chat", ap.uses_responses(luna), False)
    check("Ollama never uses Responses", ap.uses_responses(
        provider("gpt-6.3-astra", FakeOpenAI(), "ollama", "http://localhost:11434/v1")), False)

    # ---------------- Responses translator ----------------
    messages = [{"role": "system", "content": "Be brief."},
                {"role": "system", "content": "Use tools."},
                {"role": "user", "content": "What is 17% of 2340?"},
                {"role": "assistant", "content": "", "tool_calls": [
                    {"id": "call_9", "type": "function", "function": {"name": "calculate",
                                                                      "arguments": '{"expression": "x"}'}}]},
                {"role": "tool", "tool_call_id": "call_9", "content": '{"result": 397.8}'},
                {"role": "assistant", "content": "It is 397.8."},
                {"role": "user", "content": [{"type": "text", "text": "And this picture?"},
                                             {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}}]}]
    request = ap.to_responses_request(messages, {"tools": TOOLS, "response_format": {"type": "json_object"},
                                                 "max_tokens": 300, "temperature": 0.2})
    check("instructions from system messages", request["instructions"], "Be brief.\n\nUse tools.")
    check("input item types", [i.get("type") or i.get("role") for i in request["input"]],
          ["user", "function_call", "function_call_output", "assistant", "user"])
    check("tool call kept", (request["input"][1]["call_id"], request["input"][1]["name"]), ("call_9", "calculate"))
    check("tool result kept", request["input"][2]["output"], '{"result": 397.8}')
    check("image translated", request["input"][4]["content"],
          [{"type": "input_text", "text": "And this picture?"},
           {"type": "input_image", "image_url": "data:image/png;base64,AA"}])
    check("tools translated", (request["tools"][0]["name"], request["tools"][0]["type"], request["tools"][0]["strict"]),
          ("calculate", "function", False))
    check("JSON mode", request["text"], {"format": {"type": "json_object"}})
    check("token limit", request["max_output_tokens"], 300)
    check("nothing stored at OpenAI", request["store"], False)
    check("empty assistant text skipped", sum(1 for i in request["input"] if i.get("role") == "assistant"), 1)
    answer = ap.from_responses(NS(output=[NS(type="function_call", call_id="call_1", name="calculate",
                                             arguments='{"expression": "1+1"}')],
                                  usage=NS(input_tokens=50, output_tokens=8, total_tokens=58,
                                           output_tokens_details=NS(reasoning_tokens=3)), model="m"))
    call = answer.choices[0].message.tool_calls[0]
    check("tool call back", (call.id, call.function.name, json.loads(call.function.arguments)),
          ("call_1", "calculate", {"expression": "1+1"}))
    check("usage back", (answer.usage.prompt_tokens, answer.usage.completion_tokens, answer.usage.total_tokens,
                         answer.usage.completion_tokens_details.reasoning_tokens), (50, 8, 58, 3))
    text = ap.from_responses({"output": [{"type": "message", "content": [{"type": "output_text", "text": "Hi "},
                                                                         {"type": "output_text", "text": "there"}]}],
                              "usage": {"input_tokens": 1, "output_tokens": 2}})
    check("text back (dicts too)", (text.choices[0].message.content, text.choices[0].message.tool_calls,
                                    text.usage.total_tokens), ("Hi there", None, 3))
    check("empty answer", ap.from_responses(NS(output=None, usage=None)).choices[0].message.content, "")

    # ---------------- self-repair with OpenAI's real messages ----------------
    ap.LEARNED.clear()
    unknown = provider("gpt-9-mystery", FakeOpenAI())
    settings = {"tools": TOOLS}
    fixed = ap.repair_request(bad_request("On this model, function tools conflict with the default "
                                          "'reasoning_effort' in Chat Completions. To disable reasoning in Chat, "
                                          "set 'reasoning_effort' to 'none'."), unknown, settings)
    check("repair: reasoning_effort none", (fixed, settings.get("reasoning_effort")), ("reasoning_effort", "none"))
    check("repair remembered", ap.request_settings(unknown, {})["reasoning_effort"], "none")
    fixed = ap.repair_request(bad_request("Unsupported value: 'reasoning_effort' does not support 'none' with this "
                                          "model. Supported values are: 'low', 'medium' and 'high'."), unknown, settings)
    check("repair: 'none' refused -> Responses", (fixed, ap.uses_responses(unknown), "reasoning_effort" in settings),
          ("responses", True, False))
    ap.LEARNED.clear()
    codex_like = provider("gpt-9-codex", FakeOpenAI())
    fixed = ap.repair_request(not_found("This model is not supported in the v1/chat/completions endpoint. Use the "
                                        "v1/responses endpoint instead."), codex_like, {})
    check("repair: 'use v1/responses'", (fixed, ap.uses_responses(codex_like)), ("responses", True))
    settings = {"max_tokens": 100, "temperature": 0.2}
    old_style = provider("gpt-9-old", FakeOpenAI())
    check("repair: max_tokens renamed", (ap.repair_request(bad_request(
        "Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead."),
        old_style, settings), settings), ("max_completion_tokens", {"max_completion_tokens": 100, "temperature": 0.2}))
    check("repair: temperature dropped", (ap.repair_request(bad_request(
        "Unsupported value: 'temperature' does not support 0.2 with this model."), old_style, settings),
        "temperature" in settings, ap.request_settings(old_style, {"temperature": 1})), ("temperature", False, {}))
    check("unrelated error not repaired", ap.repair_request(bad_request("invalid 'messages'"), old_style, {}), None)
    check("Ollama never repaired", ap.repair_request(bad_request("set 'reasoning_effort' to 'none'"),
                                                      provider("x", FakeOpenAI(), "ollama",
                                                               "http://localhost:11434/v1"), {}), None)

    # ---------------- the chain ----------------
    ap.LEARNED.clear()
    fake = FakeOpenAI()
    chain = ap.ProviderChain([provider("gpt-6.3-astra", fake)])
    first = chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "17% of 2340?"}], tools=TOOLS)
    tool_call = first.choices[0].message.tool_calls[0]
    check("Responses model asks for a tool", tool_call.function.name, "calculate")
    history = [{"role": "user", "content": "17% of 2340?"},
               {"role": "assistant", "content": "", "tool_calls": [{"id": tool_call.id, "type": "function", "function": {
                   "name": "calculate", "arguments": tool_call.function.arguments}}]},
               {"role": "tool", "tool_call_id": tool_call.id, "content": '{"result": 397.8}'}]
    final = chain.chat.completions.create(model="x", messages=history, tools=TOOLS)
    check("Responses model answers with the result", final.choices[0].message.content, "17% of 2340 is 397.8.")
    check("all calls went to Responses", {kind for kind, _ in fake.calls}, {"responses"})
    check("usage counted", chain.usage()["openai"]["total_tokens"], 240)

    attempts = {"n": 0}

    def refuse_reasoning(kind, kwargs):
        """
        Refuse tools until reasoning_effort="none" is sent (like gpt-6-luna does).

        Inputs:
            kind (str): "chat" or "responses".
            kwargs (dict): The request.

        Returns:
            Exception | None: The refusal, or None.
        """
        attempts["n"] += 1
        if kind == "chat" and kwargs.get("tools") and kwargs.get("reasoning_effort") != "none":
            return bad_request("Function tools with reasoning_effort are not supported for this model in "
                               "/v1/chat/completions. To use function tools, use /v1/responses or set "
                               "reasoning_effort to 'none'.")
        return None

    ap.LEARNED.clear()
    fake = FakeOpenAI(refuse_reasoning)
    chain = ap.ProviderChain([provider("gpt-9-new", fake)])
    reply = chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "hi"}], tools=TOOLS)
    check("unknown model repaired and answered", (reply.choices[0].message.content, len(fake.calls)),
          ("chat answer", 2))
    chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "hi again"}], tools=TOOLS)
    check("fix remembered: no second refusal", len(fake.calls), 3)

    check("set_model", (chain.set_model("openai", "gpt-6-luna"), chain.model_of("openai")),
          ("OpenAI gpt-6-luna", "gpt-6-luna"))
    for bad, label in (("bad; name", "invalid name refused"), ("", "empty name refused")):
        try:
            chain.set_model("openai", bad)
            check(label, "accepted", "refused")
        except ToolboxError:
            pass
    try:
        chain.set_model("nobody", "gpt-6-luna")
        check("unknown provider refused", "accepted", "refused")
    except ToolboxError:
        pass
    check("model_of unknown provider", chain.model_of("nobody"), None)

    old_client = NS(chat=NS(completions=NS(create=lambda **k: None)))
    chain = ap.ProviderChain([provider("gpt-6.3-astra", old_client)])
    try:
        chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "hi"}])
        check("client without Responses API", "worked", "clear error")
    except ToolboxError as error:
        check("clear error without Responses API", "pip install -U openai" in str(error), True)

    # ---------------- default model ----------------
    check("recommended model is the default", ap.choose_openai_model(["gpt-4o-mini", "gpt-6-luna", "gpt-5.4"]),
          "gpt-6-luna")
    check("asked-for model wins", ap.choose_openai_model(["gpt-6-luna", "gpt-5.4"], "gpt-5.4"), "gpt-5.4")
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    ap.LEARNED.clear()

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
