"""
toolbox/activity.py

Records what happens in a conversation into the database (toolbox/database.py), for
one user: the conversation, every message, every tool call, generated items (metadata
only) and the token usage of every AI call. Used by both front ends - the terminal
assistant (assistant_5.py, as the local owner account) and the web app (app.py, as
the logged-in user).

Designed to be called by other scripts: methods RETURN values and never print. If the
database fails, the Recorder raises ToolboxError; callers decide whether to continue.

Every answer is also saved in page_results (page "chat") with who answered it (the AI provider, a tool or a
quick command), the latency, the time spent in the AI and the input / output / total tokens.

Secrets are never stored:
    - Arguments of password tools that could hold a secret ("text", "password",
      "passphrase" ...) are replaced by "[hidden]".
    - Results of password/PIN/passcode/QR tools are reduced to metadata
      (kind, length, strength, entropy) - the generated value is never written.
    - Output of /password, /pin, /passcode, /pattern, /passphrase, /qr, /wifi and
      /strength commands is stored as "[generated secret hidden]".

What this file provides:
    Recorder(user_id, channel="web", engine=None)
        .start_conversation(role_text, theme, title)   -> conversation id
        .user_message(text)                            -> message id (starts a conversation if needed)
        .assistant_message(text, error, seconds)       -> message id (with the turn's token totals)
        .command(text, output, record_page)            -> message ids for a quick command
        .page_result(page, input_text, output_text, ...) -> page_results id (or None; never raises)
        .tool_call(name, args, result, duration_ms)    -> tool-call id
        .generated(kind, result, details)              -> generated-item id
        .usage_hook(event)                             -> for ProviderChain(on_usage=...)
        .file_uploaded(document, sha256)               -> file id
        .chain_context(purpose)                        -> dict for chain.context
    scrub_arguments(tool_name, args), summarise_result(tool_name, result)
"""

import json
import threading

from . import database
from .errors import ToolboxError

# Tools and commands that create secrets: their values are never stored
SECRET_TOOLS = {"generate_password", "generate_passphrase", "generate_pin", "generate_complex_passcode",
                "generate_from_pattern", "password_qr_code", "check_password_strength"}
SECRET_ANSWER = "[answer with a generated password or PIN hidden]"
SECRET_QUESTION = "[question about a password hidden]"
SECRET_COMMANDS = {"/password", "/passphrase", "/pin", "/passcode", "/pattern", "/qr", "/wifi", "/strength"}
SECRET_ARGUMENT_NAMES = {"text", "password", "passphrase", "pin", "secret", "wifi_password", "characters"}
SECRET_RESULT_KEYS = {"password", "passwords", "pin", "pins", "passcode", "passcodes", "passphrase", "terminal",
                      "text", "value"}


def scrub_arguments(tool_name, args):
    """
    Remove anything secret from a tool's arguments before storing them.

    Inputs:
        tool_name (str): The tool.
        args (dict):     Its arguments.

    Returns:
        dict: A copy with secret values replaced by "[hidden]" (other values kept, made JSON-friendly).
    """
    clean = {}
    for key, value in (args or {}).items():
        if tool_name in SECRET_TOOLS and key in SECRET_ARGUMENT_NAMES:
            clean[key] = "[hidden]"
            continue
        try:
            json.dumps(value)
            clean[key] = value
        except (TypeError, ValueError):
            clean[key] = str(value)[:200]
    return clean


def summarise_result(tool_name, result):
    """
    A short, secret-free description of a tool's result for the database.

    Inputs:
        tool_name (str): The tool.
        result (dict):   Its result (or {"error": ...}).

    Returns:
        str: At most 1000 characters.
    """
    if not isinstance(result, dict):
        return str(result)[:1000]
    if "error" in result:
        return ("error: " + str(result["error"]))[:1000]
    if tool_name in SECRET_TOOLS:
        safe = {key: value for key, value in result.items() if key not in SECRET_RESULT_KEYS}
        return ("[secret hidden] " + json.dumps(safe, default=str))[:1000]
    if tool_name in ("search_files", "read_file", "ask_image"):
        meta = {key: result[key] for key in ("sources", "file", "kind", "shortened", "note") if key in result}
        return json.dumps(meta, default=str)[:1000]
    return json.dumps(result, default=str)[:1000]


class Recorder:
    """
    Writes one user's conversation activity and token usage to the database.

    Inputs (constructor):
        user_id (int):          The user the activity belongs to.
        channel (str):          "web" or "terminal".
        engine (Engine | None): Database engine (None = database.get_engine()).

    Output:
        A recorder object; see the module description for its methods. Attributes:
        .conversation_id (int | None), .user_id (int), .turn (token totals of the current answer).
    """

    def __init__(self, user_id, channel="web", engine=None):
        """
        Remember the user and start with no conversation.

        Inputs:
            See the class description.

        Returns:
            None.

        Raises:
            ToolboxError: If user_id is not a whole number.
        """
        if isinstance(user_id, bool) or not isinstance(user_id, int):
            raise ToolboxError("Recorder needs a user id (whole number).")
        self.user_id, self.channel, self.engine = user_id, channel, engine
        self.conversation_id = None
        self.last_question = ""
        self.role_text, self.theme = None, None
        self._lock = threading.Lock()
        self.turn = self._empty_turn()

    @staticmethod
    def _empty_turn():
        """
        Token totals for a new answer.

        Inputs:
            None.

        Returns:
            dict: {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "provider": None, "model": None,
                   "secret": False, "ai_latency_ms": 0, "tools": 0}
        """
        return {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "provider": None, "model": None,
                "secret": False, "ai_latency_ms": 0, "tools": 0}

    # ----- conversations and messages -----
    def start_conversation(self, role_text=None, theme=None, title=None):
        """
        Start a new conversation (the next messages belong to it).

        Inputs:
            role_text (str | None): The assistant's role.
            theme (str | None):     The avatar/role theme key.
            title (str | None):     A title (e.g. the first question).

        Returns:
            int: The conversation id.
        """
        self.role_text, self.theme = role_text or self.role_text, theme or self.theme
        row = database.create_conversation(self.user_id, title=title, role_text=self.role_text, theme=self.theme,
                                           channel=self.channel, engine=self.engine)
        self.conversation_id = row["id"]
        return self.conversation_id

    def set_role(self, role_text, theme=None):
        """
        Remember the role (used for the next conversation that starts).

        Inputs:
            role_text (str):      The assistant's role.
            theme (str | None):   The theme key.

        Returns:
            None.
        """
        self.role_text, self.theme = role_text, theme or self.theme

    def _ensure_conversation(self, title):
        """
        Start a conversation if none is open.

        Inputs:
            title (str): Title to use for a new conversation.

        Returns:
            int: The conversation id.
        """
        if self.conversation_id is None:
            self.start_conversation(title=(title or "Conversation")[:120])
        return self.conversation_id

    def user_message(self, text):
        """
        Store what the user typed (and reset the answer's token totals).

        Inputs:
            text (str): The message.

        Returns:
            int: The message id.
        """
        self._ensure_conversation(text)
        with self._lock:
            self.turn = self._empty_turn()
            self.last_question = str(text or "")
        return database.add_message(self.conversation_id, "user", text, engine=self.engine)["id"]

    def assistant_message(self, text, error=False, seconds=None):
        """
        Store the assistant's answer with the token totals of all AI calls made for it,
        and link those calls' usage rows and tool calls to it.

        Inputs:
            text (str):              The answer.
            error (bool):            Whether it is an error message.
            seconds (float | None):  How long it took.

        Returns:
            int: The message id.
        """
        self._ensure_conversation("Conversation")
        with self._lock:
            turn, self.turn = self.turn, self._empty_turn()
        if turn.get("secret") and not error:           # a generated password / PIN is in the answer text
            text = SECRET_ANSWER
        row = database.add_message(self.conversation_id, "assistant", text, provider=turn["provider"],
                                   model=turn["model"], input_tokens=turn["input_tokens"],
                                   output_tokens=turn["output_tokens"], total_tokens=turn["total_tokens"],
                                   seconds=seconds, error=error, engine=self.engine)
        database.attach_message(self.conversation_id, row["id"], engine=self.engine)
        if turn["provider"] and turn["total_tokens"]:
            layer = turn["provider"]
        else:
            layer = "tool" if turn["tools"] else "rules"
        self.page_result("chat", SECRET_QUESTION if turn.get("secret") else self.last_question, text,
                         layer="error" if error else layer, provider=turn["provider"], model=turn["model"],
                         latency_ms=int(seconds * 1000) if seconds is not None else None,
                         ai_latency_ms=turn["ai_latency_ms"] if turn["total_tokens"] else None, input_tokens=turn["input_tokens"],
                         output_tokens=turn["output_tokens"], total_tokens=turn["total_tokens"], ok=not error)
        return row["id"]

    def command(self, text, output, record_page=True):
        """
        Store a quick command and its output (outputs that contain secrets are hidden).

        Inputs:
            text (str):          The command, e.g. "/pin 6".
            output (str):        What it printed.
            record_page (bool):  Also save it in page_results as a Chat answer (False when another page, such
                                 as अनुवाद, records the answer itself).

        Returns:
            tuple[int, int]: (command message id, output message id)
        """
        word = (text or "").strip().split(" ", 1)[0].lower()
        self._ensure_conversation(text)
        first = database.add_message(self.conversation_id, "command", text if word != "/strength" else word,
                                     engine=self.engine)["id"]
        shown = "[generated secret hidden]" if word in SECRET_COMMANDS else output
        second = database.add_message(self.conversation_id, "assistant", shown, engine=self.engine)["id"]
        if word in SECRET_COMMANDS - {"/strength"}:
            self.generated(word.lstrip("/"), {}, {"command": word})
        if record_page:
            self.page_result("chat", text if word != "/strength" else word, shown, layer="command")
        return first, second

    # ----- tools, generated items, usage, files -----
    def tool_call(self, name, args, result, duration_ms=None):
        """
        Store one tool call (secrets removed) and, for password tools, the generated item.

        Inputs:
            name (str):               The tool name.
            args (dict):              Its arguments.
            result (dict):            Its result.
            duration_ms (int | None): How long it took.

        Returns:
            int: The tool-call id.
        """
        ok = isinstance(result, dict) and "error" not in result
        row = database.add_tool_call(name, scrub_arguments(name, args), summarise_result(name, result), ok,
                                     conversation_id=self.conversation_id, duration_ms=duration_ms, engine=self.engine)
        with self._lock:
            self.turn["tools"] += 1
        if name in SECRET_TOOLS:                         # the answer will contain the secret: do not store it
            with self._lock:
                self.turn["secret"] = True
        if ok and name in SECRET_TOOLS - {"check_password_strength"}:
            self.generated(name.replace("generate_", "").replace("password_qr_code", "qr"), result)
        return row["id"]

    def generated(self, kind, result=None, details=None):
        """
        Record that something secret was generated - only its metadata.

        Inputs:
            kind (str):             E.g. "password", "pin", "qr".
            result (dict | None):   The generator's result (only non-secret fields are used).
            details (dict | None):  Extra non-secret facts.

        Returns:
            int: The generated-item id.
        """
        result = result or {}
        length = result.get("length")
        if length is None and isinstance(result.get("words"), int):
            length = result["words"]
        extra = dict(details or {})
        for key in ("charset", "character_pool", "count", "content_type", "qr_version"):
            if key in result:
                extra[key] = result[key]
        if "passwords" in result:
            extra["count"] = len(result["passwords"])
        row = database.add_generated_item(self.user_id, kind, length=length, strength=result.get("strength"),
                                          entropy_bits=result.get("entropy_bits"), details=extra,
                                          conversation_id=self.conversation_id, engine=self.engine)
        return row["id"]

    def usage_hook(self, event):
        """
        Record one AI call's token usage (for ProviderChain(on_usage=...)) and add it to the answer's totals.

        Inputs:
            event (dict): {"provider", "model", "input_tokens", "output_tokens", "total_tokens",
                           "latency_ms", "purpose", ...} from the chain.

        Returns:
            dict: database.record_usage() result.
        """
        result = database.record_usage(
            self.user_id, event.get("provider") or "unknown", event.get("model") or "unknown",
            int(event.get("input_tokens") or 0), int(event.get("output_tokens") or 0),
            total_tokens=int(event.get("total_tokens") or 0), purpose=event.get("purpose") or "chat",
            conversation_id=event.get("conversation_id") or self.conversation_id, latency_ms=event.get("latency_ms"),
            engine=self.engine)
        with self._lock:
            for key in ("input_tokens", "output_tokens", "total_tokens"):
                self.turn[key] += int(event.get(key) or 0)
            self.turn["ai_latency_ms"] += int(event.get("latency_ms") or 0)
            self.turn["provider"], self.turn["model"] = event.get("provider"), event.get("model")
        return result

    def page_result(self, page, input_text, output_text, **fields):
        """
        Save one answer in page_results for this user (and this conversation, for the chat). Never raises:
        saving the history must not break an answer.

        Inputs:
            page (str):         database.PAGES key ("chat", "anuvada", "calculator" ...).
            input_text (str):   The question (never a generated secret).
            output_text (str):  The answer as shown.
            **fields:           Passed on to database.record_page_result (layer, provider, model, latency_ms,
                                ai_latency_ms, input_tokens, output_tokens, total_tokens, ok, item, details).

        Returns:
            int | None: The row id, or None when it could not be saved.
        """
        try:
            if page == "chat":
                fields.setdefault("conversation_id", self.conversation_id)
            return database.record_page_result(self.user_id, page, input_text, output_text, engine=self.engine,
                                               **fields)
        except Exception:                               # the history is a bonus, never an error
            return None

    def file_uploaded(self, document, sha256=None):
        """
        Record an uploaded (or indexed) file with its extracted text.

        Inputs:
            document (dict): A document_reader.read_document() result.
            sha256 (str | None): Content fingerprint (default: the document's fingerprint).

        Returns:
            int: The file id.
        """
        meta = document.get("metadata") or {}
        sheets = meta.get("sheets")
        text = "\n\n".join(f"[{s.get('location')}]\n{s.get('text', '')}" for s in document.get("sections", []))
        row = database.add_uploaded_file(
            self.user_id, document.get("relative_path") or document.get("file"), kind=document.get("kind"),
            size_bytes=document.get("file_bytes"), sha256=sha256 or document.get("fingerprint"),
            pages=meta.get("pages"), sheets=len(sheets) if isinstance(sheets, list) else None,
            slides=meta.get("slides"), extracted_text=text, engine=self.engine)
        return row["id"]

    def chain_context(self, purpose="chat"):
        """
        The context to put on a ProviderChain before an AI call (so usage rows know what they were for).

        Inputs:
            purpose (str): "chat", "tool_learning", "summary", "welcome", ...

        Returns:
            dict: {"purpose", "user_id", "conversation_id"}
        """
        return {"purpose": purpose, "user_id": self.user_id, "conversation_id": self.conversation_id}
