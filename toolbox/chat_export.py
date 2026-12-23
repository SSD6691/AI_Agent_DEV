"""
toolbox/chat_export.py

Download a chat in the format the user wants. One module serves the web app (current chat and
My account -> History) and the terminal (/export FORMAT).

What happens in this file:
  1. A chat from any source is turned into one simple shape (a "chat" dict):
       from_web(...)      - the web app's st.session_state.messages
       from_database(...) - a saved conversation (My account -> History)
       from_history(...)  - the terminal's conversation history
     Each message is {"who": "user" | "assistant" | "command", "text", "time", "qr": [PNG bytes], "secret"}.
     "secret" marks answers that contain a generated password, PIN or Wi-Fi QR code.
  2. export(chat, fmt, hide_secrets=True) builds the file in memory and returns (bytes, file name, MIME type):
       docx, pdf, xlsx, pptx, html, md, txt, csv, json, png, jpeg
     - Generated passwords and PINs are left out by default (hide_secrets=False keeps them).
     - Formulas become readable text (x² + y², √2 ...); the HTML file keeps them and draws them with KaTeX.
     - QR codes are included as pictures (docx, pdf, xlsx, pptx, html, md, json, images).
     - Emoji are dropped in PDF and image files (the bundled fonts have no emoji).
     - Every script prints correctly (toolbox/text_render.py): PDFs use HarfBuzz shaping with the Noto fonts as
       fallbacks (Indian scripts joined, Urdu right to left); in pictures, lines in those scripts are drawn by
       resvg. Chinese / Japanese / Korean need their fonts downloaded first.
     - The look follows the chat's role: a superhero's colours (e.g. Batman's dark and gold) or the
       role's own look, in DOCX, PDF, HTML, PPTX and image files.
     - Pictures (png/jpeg) longer than one page come as a .zip of numbered pages.
  3. save(...) writes the file to a folder (the terminal uses Output_Files/).

Nothing here calls an AI or the network.
"""

import base64
import csv
import html
import io
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path

from toolbox import ToolboxError, formatting, role_themes, text_render

try:                                                   # hero looks register themselves on import
    from toolbox import hero_themes
except Exception:                                      # pragma: no cover - the export still works without
    hero_themes = None

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_REGULAR = FONT_DIR / "DejaVuSans.ttf"
FONT_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"

SECRET_TEXT = "[generated password or PIN left out]"
SECRET_TOOLS = {"generate_password", "generate_passphrase", "generate_pin", "generate_complex_passcode",
                "generate_from_pattern", "password_qr_code"}
SECRET_COMMANDS = {"/password", "/passphrase", "/pin", "/passcode", "/pattern", "/qr", "/wifi"}

# key -> (label, file extension, MIME type)
FORMATS = {
    "docx": ("Word document (.docx)", "docx",
             "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "pdf": ("PDF (.pdf)", "pdf", "application/pdf"),
    "xlsx": ("Excel workbook (.xlsx)", "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "pptx": ("PowerPoint slides (.pptx)", "pptx",
             "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    "html": ("Web page (.html)", "html", "text/html"),
    "md": ("Markdown (.md)", "md", "text/markdown"),
    "txt": ("Plain text (.txt)", "txt", "text/plain"),
    "csv": ("CSV table (.csv)", "csv", "text/csv"),
    "json": ("JSON data (.json)", "json", "application/json"),
    "png": ("PNG picture (.png)", "png", "image/png"),
    "jpeg": ("JPEG picture (.jpeg)", "jpeg", "image/jpeg"),
}
WHO_LABEL = {"user": "You", "assistant": "Assistant", "command": "Command"}
_EMOJI = re.compile("[\U00010000-\U0010FFFF\uFE0E\uFE0F\u200D\u20E3\u2600-\u27BF\u2B00-\u2BFF]")


# ---------------------------------------------------------------------------
# Building a chat
# ---------------------------------------------------------------------------
def make_chat(messages, title="Chat", role="", look=None):
    """
    Wrap messages into a chat dict (title, role, look, export time).

    Inputs:
        messages (list[dict]): Normalised messages (see the file comment).
        title (str):           The chat's title.
        role (str):            The assistant's role, e.g. "Batman (DC superhero)".
        look (str | None):     A role_themes key; None = worked out from the role.

    Returns:
        dict: {"title", "role", "look", "exported", "messages"}.
    """
    return {"title": str(title or "Chat")[:200], "role": str(role or "")[:200],
            "look": look or look_for_role(role), "exported": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "messages": list(messages or [])}


def look_for_role(role):
    """
    The page look for a role: a superhero's own look, or the look of the role's avatar theme.

    Inputs:
        role (str): The role text.

    Returns:
        str: A role_themes key (e.g. "hero_batman", "chef", "assistant").
    """
    try:
        from toolbox import avatar, personas
        theme = personas.avatar_theme_for(role) or avatar.detect_theme(role)
        return hero_themes.look_key(role, theme) if hero_themes else theme
    except Exception:
        return "assistant"


def _message(who, text, time="", qr=None, secret=False):
    """
    One normalised message.

    Inputs:
        who (str):           "user", "assistant" or "command".
        text (str):          The text (Markdown).
        time (str):          When, as text ("" when unknown).
        qr (list | None):    QR code PNG images.
        secret (bool):       Whether it holds a generated password or PIN.

    Returns:
        dict: The message.
    """
    return {"who": who if who in WHO_LABEL else "assistant", "text": str(text or ""), "time": str(time or ""),
            "qr": [png for png in (qr or []) if isinstance(png, (bytes, bytearray))], "secret": bool(secret)}


def from_web(messages):
    """
    Normalise the web app's chat (st.session_state.messages).

    Inputs:
        messages (list[dict]): {"role", "content", "events", "qr", "time" ...} items.

    Returns:
        list[dict]: Normalised messages. An answer is "secret" when a password/PIN tool ran for it or the
                    question was a secret command such as /pin or /wifi.
    """
    out, last_question = [], ""
    for item in messages or []:
        try:
            role = item.get("role")
            if role == "user":
                last_question = str(item.get("content") or "")
                command = last_question.startswith("/")
                out.append(_message("command" if command else "user", last_question, item.get("time", "")))
                continue
            tools = {(event.get("data") or {}).get("name") for event in item.get("events") or []
                     if event.get("kind") == "tool"}
            secret = bool(tools & SECRET_TOOLS) or bool(item.get("qr")) or \
                (last_question.split(" ", 1)[0].lower() in SECRET_COMMANDS)
            out.append(_message("assistant", item.get("content", ""), item.get("time", ""), item.get("qr"), secret))
        except Exception:                              # one odd message must not stop the download
            continue
    return out


def from_database(rows):
    """
    Normalise a saved conversation (database.get_messages rows).

    Inputs:
        rows (list[dict]): {"sender", "content", "created_at" ...} rows.

    Returns:
        list[dict]: Normalised messages (secrets are already hidden when saved).
    """
    out = []
    for row in rows or []:
        try:
            when = row.get("created_at")
            when = when.strftime("%Y-%m-%d %H:%M") if hasattr(when, "strftime") else str(when or "")[:16]
            text = str(row.get("content") or "")
            secret = text.startswith("[answer with a generated") or text.startswith("[generated secret")
            out.append(_message(row.get("sender", "assistant"), text, when, secret=secret))
        except Exception:
            continue
    return out


def from_history(history):
    """
    Normalise the terminal's conversation history (OpenAI-style messages).

    Inputs:
        history (list[dict]): {"role": "system" | "user" | "assistant" | "tool", "content", "tool_calls"?} items.

    Returns:
        list[dict]: User questions and the assistant's final answers; an answer is "secret" when a
                    password/PIN tool ran in that turn.
    """
    out, secret_turn = [], False
    for item in history or []:
        try:
            role = item.get("role")
            if role == "user":
                secret_turn = False
                out.append(_message("user", item.get("content", "")))
            elif role == "assistant":
                calls = item.get("tool_calls") or []
                names = {(c.get("function") or {}).get("name") if isinstance(c, dict) else
                         getattr(getattr(c, "function", None), "name", None) for c in calls}
                if names & SECRET_TOOLS:
                    secret_turn = True
                if item.get("content") and not calls:
                    out.append(_message("assistant", item["content"], secret=secret_turn))
        except Exception:
            continue
    return out


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------
def prepared(chat, hide_secrets=True):
    """
    The messages to write: secrets replaced (and their QR codes dropped) unless the user keeps them.

    Inputs:
        chat (dict):         A chat from make_chat().
        hide_secrets (bool): Leave out generated passwords and PINs.

    Returns:
        list[dict]: Copies of the messages, ready to write.
    """
    out = []
    for message in chat.get("messages", []):
        item = dict(message)
        if hide_secrets and item.get("secret"):
            item["text"], item["qr"] = SECRET_TEXT, []
        out.append(item)
    return out


def plain_text(text):
    """
    Markdown answer -> readable plain text: formulas as text, no ** / # / ``` marks.

    Inputs:
        text (str): The Markdown text.

    Returns:
        str: Plain text.
    """
    try:
        text = formatting.for_terminal(str(text or ""))
    except Exception:
        text = str(text or "")
    text = re.sub(r"^```[^\n]*\n?", "", text, flags=re.M)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)
    text = re.sub(r"`([^`\n]+)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", text)
    text = re.sub(r"<[^>]+>", "", text)
    return text.strip()


def no_emoji(text):
    """
    Remove emoji (for PDF and picture files, whose font has none).

    Inputs:
        text (str): Any text.

    Returns:
        str: The text without emoji; spaces left behind are tidied.
    """
    return re.sub(r"[ \t]{2,}", " ", _EMOJI.sub("", str(text or "")))


def _colours(chat):
    """
    The colours for a chat's look.

    Inputs:
        chat (dict): A chat.

    Returns:
        dict: {"bg", "surface", "text", "muted", "accent", "hero": (3 colours), "dark", "heading", "body"}.
    """
    try:
        theme = role_themes.get_theme(chat.get("look") or "assistant")
    except Exception:
        theme = role_themes.get_theme("assistant")
    hero = theme.get("hero") or (theme["accent"], theme["accent"], theme["accent"])
    return {"bg": theme["bg"], "surface": theme["surface"], "text": theme["text"], "muted": theme["muted"],
            "accent": theme["accent"], "hero": tuple(hero)[:3], "dark": bool(theme.get("dark")),
            "heading": theme.get("heading_font", "Inter"), "body": theme.get("body_font", "Inter"),
            "border": theme.get("border", theme["muted"])}


def _rgb(colour):
    """
    "#RRGGBB" -> (r, g, b).

    Inputs:
        colour (str): A hex colour.

    Returns:
        tuple[int, int, int]: The colour's parts (black on bad input).
    """
    try:
        value = str(colour).lstrip("#")
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return (0, 0, 0)


def _speaker(message):
    """
    The label shown for a message, with its time when known.

    Inputs:
        message (dict): A normalised message.

    Returns:
        str: E.g. "You · 14:02".
    """
    label = WHO_LABEL.get(message["who"], "Assistant")
    return f"{label} · {message['time']}" if message.get("time") else label


def file_name(chat, fmt, many_pages=False):
    """
    The download's file name.

    Inputs:
        chat (dict):       A chat.
        fmt (str):         A FORMATS key.
        many_pages (bool): Pictures over several pages (a .zip).

    Returns:
        str: E.g. "assistant5_chat_20261221_1402.pdf".
    """
    stamp = re.sub(r"[^0-9]", "", chat.get("exported", ""))[:12] or datetime.now().strftime("%Y%m%d%H%M")
    extension = "zip" if many_pages else FORMATS[fmt][1]
    return f"assistant5_chat_{stamp[:8]}_{stamp[8:12]}.{extension}"


# ---------------------------------------------------------------------------
# Text formats
# ---------------------------------------------------------------------------
def to_txt(chat, messages):
    """
    Plain text.

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: UTF-8 text.
    """
    lines = [chat["title"], f"Role: {chat['role'] or 'assistant'}", f"Exported: {chat['exported']}", "=" * 60, ""]
    for message in messages:
        lines += [f"[{_speaker(message)}]", plain_text(message["text"])]
        if message["qr"]:
            lines.append(f"({len(message['qr'])} QR code(s) - see a PDF, Word or picture download)")
        lines.append("")
    return "\n".join(lines).encode("utf-8")


def to_md(chat, messages):
    """
    Markdown (formulas kept as written; QR codes as embedded pictures).

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: UTF-8 Markdown.
    """
    parts = [f"# {chat['title']}", "", f"*Role:* {chat['role'] or 'assistant'}  ", f"*Exported:* {chat['exported']}",
             ""]
    for message in messages:
        parts += [f"### {_speaker(message)}", "", message["text"], ""]
        for number, png in enumerate(message["qr"], 1):
            parts += [f"![QR code {number}](data:image/png;base64,{base64.b64encode(png).decode()})", ""]
    return "\n".join(parts).encode("utf-8")


def to_csv(chat, messages):
    """
    A CSV table: number, time, who, message (opens in Excel with the right characters).

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: UTF-8 CSV with a byte-order mark.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["#", "time", "who", "message", "qr_codes"])
    for number, message in enumerate(messages, 1):
        writer.writerow([number, message["time"], WHO_LABEL.get(message["who"]), plain_text(message["text"]),
                         len(message["qr"])])
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def to_json(chat, messages):
    """
    JSON data (QR codes as base64 PNG).

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: UTF-8 JSON.
    """
    data = {"title": chat["title"], "role": chat["role"], "exported": chat["exported"],
            "messages": [{"who": m["who"], "time": m["time"], "text": m["text"],
                          "qr_png_base64": [base64.b64encode(png).decode() for png in m["qr"]]} for m in messages]}
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def _inline_html(text):
    """
    Escape a line and turn **bold**, *italic*, `code` and [links](https://...) into HTML.

    Inputs:
        text (str): One line of Markdown.

    Returns:
        str: Safe HTML.
    """
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s\"']+)\)", r'<a href="\2" rel="noopener">\1</a>', text)


def markdown_to_html(text):
    """
    A small, safe Markdown -> HTML converter (headings, lists, code blocks, paragraphs). Formulas in
    $...$ and $$...$$ are kept for KaTeX. Raw HTML in the text is shown as text, never run.

    Inputs:
        text (str): Markdown.

    Returns:
        str: HTML.
    """
    out, paragraph, in_code, code, in_list = [], [], False, [], None

    def flush():
        """Close the open paragraph. Inputs: None. Returns: None."""
        if paragraph:
            out.append("<p>" + "<br>".join(_inline_html(line) for line in paragraph) + "</p>")
            paragraph.clear()

    def close_list():
        """Close the open list. Inputs: None. Returns: None."""
        nonlocal in_list
        if in_list:
            out.append(f"</{in_list}>")
            in_list = None

    for line in str(text or "").split("\n"):
        if line.strip().startswith("```"):
            if in_code:
                out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
                code, in_code = [], False
            else:
                flush()
                close_list()
                in_code = True
            continue
        if in_code:
            code.append(line)
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)", line)
        bullet = re.match(r"^\s*[-*+]\s+(.*)", line)
        numbered = re.match(r"^\s*\d+[.)]\s+(.*)", line)
        if heading:
            flush()
            close_list()
            level = min(len(heading.group(1)) + 2, 6)
            out.append(f"<h{level}>{_inline_html(heading.group(2))}</h{level}>")
        elif bullet or numbered:
            flush()
            kind = "ul" if bullet else "ol"
            if in_list != kind:
                close_list()
                out.append(f"<{kind}>")
                in_list = kind
            out.append(f"<li>{_inline_html((bullet or numbered).group(1))}</li>")
        elif not line.strip():
            flush()
            close_list()
        else:
            close_list()
            paragraph.append(line)
    if in_code:
        out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
    flush()
    close_list()
    return "\n".join(out)


def to_html(chat, messages):
    """
    A standalone web page in the chat's look; formulas drawn with KaTeX (loaded from a CDN when online,
    shown as written when offline).

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: UTF-8 HTML.
    """
    c = _colours(chat)
    fonts = "&family=".join(f.replace(" ", "+") for f in {c["heading"], c["body"]})
    bubbles = []
    for message in messages:
        pictures = "".join(f'<img class="qr" alt="QR code" src="data:image/png;base64,'
                           f'{base64.b64encode(png).decode()}">' for png in message["qr"])
        body = (f"<pre>{html.escape(message['text'])}</pre>" if message["who"] == "command"
                else markdown_to_html(message["text"]))
        bubbles.append(f'<section class="msg {message["who"]}"><div class="who">{html.escape(_speaker(message))}'
                       f'</div>{body}{pictures}</section>')
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(chat['title'])}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={fonts}&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
  onload="renderMathInElement(document.body,{{delimiters:[{{left:'$$',right:'$$',display:true}},{{left:'$',right:'$',display:false}}]}})"></script>
<style>
body {{background: {c['bg']}; color: {c['text']}; font-family: '{c['body']}', system-ui, sans-serif;
  max-width: 860px; margin: 0 auto; padding: 24px; line-height: 1.55;}}
header {{background: linear-gradient(120deg, {c['hero'][0]}, {c['hero'][1]} 55%, {c['hero'][2]}); color: #FFFFFF;
  border-radius: 16px; padding: 20px 24px; margin-bottom: 20px;}}
header h1 {{font-family: '{c['heading']}', serif; margin: 0 0 6px;}}
header p {{margin: 2px 0;}}
.msg {{background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 14px; padding: 12px 16px;
  margin: 12px 0;}}
.msg.user {{border-left: 5px solid {c['accent']};}}
.who {{font-weight: 700; color: {c['accent'] if not c['dark'] else c['text']}; margin-bottom: 4px;}}
pre {{white-space: pre-wrap; background: rgba(127,127,127,.12); padding: 8px; border-radius: 8px;}}
a {{color: inherit;}}
img.qr {{width: 180px; height: 180px; image-rendering: pixelated; background: #FFFFFF; padding: 6px;}}
footer {{color: {c['muted']}; font-size: .85em; margin-top: 24px;}}
</style></head><body>
<header><h1>{html.escape(chat['title'])}</h1><p>{html.escape(chat['role'] or 'assistant')}</p>
<p>Exported {html.escape(chat['exported'])}</p></header>
{chr(10).join(bubbles)}
<footer>Downloaded from विद्यावर्धिनी सखा.</footer>
</body></html>"""
    return page.encode("utf-8")


# ---------------------------------------------------------------------------
# Office formats
# ---------------------------------------------------------------------------
def to_docx(chat, messages):
    """
    A Word document in the chat's colours (title band, coloured speaker names, QR pictures).

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: The .docx file.
    """
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    c = _colours(chat)
    document = Document()
    style = document.styles["Normal"]
    style.font.name, style.font.size = "Calibri", Pt(11)
    title = document.add_paragraph()
    shading = OxmlElement("w:shd")                      # the title band in the look's header colour
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:fill"), c["hero"][0].lstrip("#"))
    title._p.get_or_add_pPr().append(shading)
    run = title.add_run(chat["title"])
    run.bold, run.font.size, run.font.color.rgb = True, Pt(22), RGBColor(255, 255, 255)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    info = document.add_paragraph()
    info.add_run(f"Role: {chat['role'] or 'assistant'}    Exported: {chat['exported']}").italic = True
    accent = RGBColor(*_rgb(c["accent"] if not c["dark"] else c["hero"][2]))
    for message in messages:
        who = document.add_paragraph()
        name = who.add_run(_speaker(message))
        name.bold, name.font.color.rgb = True, accent
        who.paragraph_format.space_before = Pt(10)
        text = plain_text(message["text"]) if message["who"] != "command" else message["text"]
        for block in text.split("\n"):
            paragraph = document.add_paragraph(block)
            paragraph.paragraph_format.space_after = Pt(2)
            if message["who"] == "command":
                for piece in paragraph.runs:
                    piece.font.name = "Consolas"
        for png in message["qr"]:
            document.add_picture(io.BytesIO(png), width=Inches(1.6))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def to_xlsx(chat, messages):
    """
    An Excel workbook: one row per message, header in the look's colour, QR pictures beside their row.

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: The .xlsx file.
    """
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as XlImage
    from openpyxl.styles import Alignment, Font, PatternFill

    c = _colours(chat)
    book = Workbook()
    sheet = book.active
    sheet.title = "Chat"
    sheet["A1"] = chat["title"]
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = f"Role: {chat['role'] or 'assistant'} · Exported: {chat['exported']}"
    header = ["#", "Time", "Who", "Message", "QR code"]
    sheet.append([])
    sheet.append(header)
    fill = PatternFill("solid", fgColor=c["hero"][0].lstrip("#"))
    for cell in sheet[4]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), fill
    for width, column in zip((5, 18, 12, 100, 22), "ABCDE"):
        sheet.column_dimensions[column].width = width
    for number, message in enumerate(messages, 1):
        text = plain_text(message["text"])
        if text[:1] in "=+-@":                          # never let a message run as a spreadsheet formula
            text = "'" + text
        sheet.append([number, message["time"], WHO_LABEL.get(message["who"]), text[:32000], ""])
        row = sheet.max_row
        sheet.cell(row, 4).alignment = Alignment(wrap_text=True, vertical="top")
        lines = sum(max(1, len(part) // 95 + 1) for part in text.split("\n"))
        sheet.row_dimensions[row].height = min(409, max(15, 15 * lines))
        for png in message["qr"][:1]:
            picture = XlImage(io.BytesIO(png))
            picture.width = picture.height = 110
            sheet.add_image(picture, f"E{row}")
            sheet.row_dimensions[row].height = max(sheet.row_dimensions[row].height, 90)
    sheet.freeze_panes = "A5"
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def to_pptx(chat, messages):
    """
    PowerPoint slides: a title slide in the look's colours, then one slide per message (long answers are
    split over several slides).

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: The .pptx file.
    """
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    c = _colours(chat)
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    blank = deck.slide_layouts[6]

    def paint(slide, colour):
        """Fill a slide's background. Inputs: slide, colour (hex). Returns: None."""
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor(*_rgb(colour))

    def textbox(slide, left, top, width, height, text, size, colour, bold=False):
        """Add a wrapped text box. Inputs: position/size in inches, text, font size, hex colour. Returns: None."""
        frame = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height)).text_frame
        frame.word_wrap = True
        for number, line in enumerate(text.split("\n")):
            paragraph = frame.paragraphs[0] if number == 0 else frame.add_paragraph()
            paragraph.text = line
            for run in paragraph.runs:
                run.font.size, run.font.bold = Pt(size), bold
                run.font.color.rgb = RGBColor(*_rgb(colour))

    cover = deck.slides.add_slide(blank)
    paint(cover, c["hero"][0])
    textbox(cover, 0.8, 2.4, 11.7, 1.4, chat["title"], 40, "#FFFFFF", bold=True)
    textbox(cover, 0.8, 3.9, 11.7, 1.2, f"{chat['role'] or 'assistant'}\nExported {chat['exported']}", 20, "#FFFFFF")
    for message in messages:
        text = plain_text(message["text"]) or " "
        chunks = [text[i:i + 1100] for i in range(0, len(text), 1100)] or [" "]
        for part, chunk in enumerate(chunks):
            slide = deck.slides.add_slide(blank)
            paint(slide, c["bg"])
            band = slide.shapes.add_shape(1, 0, 0, deck.slide_width, Inches(0.9))
            band.fill.solid()
            band.fill.fore_color.rgb = RGBColor(*_rgb(c["hero"][0] if message["who"] != "user" else c["accent"]))
            band.line.fill.background()
            label = _speaker(message) + (f" ({part + 1}/{len(chunks)})" if len(chunks) > 1 else "")
            textbox(slide, 0.5, 0.15, 12, 0.7, label, 24, "#FFFFFF", bold=True)
            width = 9.5 if message["qr"] and part == 0 else 12.3
            textbox(slide, 0.5, 1.2, width, 5.9, chunk, 16 if len(chunk) < 600 else 13, c["text"])
            if part == 0:
                for number, png in enumerate(message["qr"][:2]):
                    slide.shapes.add_picture(io.BytesIO(png), Inches(10.3), Inches(1.3 + number * 2.9),
                                             Inches(2.6), Inches(2.6))
    buffer = io.BytesIO()
    deck.save(buffer)
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# PDF and pictures
# ---------------------------------------------------------------------------
def to_pdf(chat, messages):
    """
    A PDF in the chat's colours (title band, coloured speaker names), with QR pictures. Uses the bundled
    DejaVu font so accented letters, Greek and maths symbols print; emoji are dropped.

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.

    Returns:
        bytes: The .pdf file.

    Raises:
        ToolboxError: If the bundled font is missing.
    """
    from fpdf import FPDF

    if not FONT_REGULAR.is_file() or not FONT_BOLD.is_file():
        raise ToolboxError(f"The PDF font is missing: {FONT_DIR}")
    c = _colours(chat)
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_font("DejaVu", "", str(FONT_REGULAR))
    pdf.add_font("DejaVu", "B", str(FONT_BOLD))
    try:
        fonts = text_render.setup_pdf(pdf, [chat["title"]] + [m["text"] for m in messages])
    except Exception:                                  # without extra fonts the PDF still prints Latin text
        fonts = {"scripts": {}}
    pdf.set_title(no_emoji(chat["title"]))
    pdf.add_page()
    pdf.set_fill_color(*_rgb(c["hero"][0]))
    pdf.rect(0, 0, pdf.w, 34, style="F")
    pdf.set_fill_color(*_rgb(c["hero"][2]))
    pdf.rect(0, 34, pdf.w, 2, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("DejaVu", "B", 18)
    pdf.set_xy(12, 8)
    pdf.cell(0, 9, no_emoji(chat["title"])[:80])
    pdf.set_font("DejaVu", "", 10)
    pdf.set_xy(12, 19)
    pdf.cell(0, 6, no_emoji(f"{chat['role'] or 'assistant'} · exported {chat['exported']}")[:110])
    pdf.set_y(42)
    name_colour = _rgb(c["accent"] if not c["dark"] else c["hero"][0])
    for message in messages:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("DejaVu", "B", 11)
        pdf.set_text_color(*name_colour)
        pdf.cell(0, 7, no_emoji(_speaker(message)), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("DejaVu", "", 10.5)
        pdf.set_text_color(30, 30, 30)
        text = no_emoji(plain_text(message["text"]) if message["who"] != "command" else message["text"])
        for line in (text or " ").split("\n"):        # each line in its own script's font
            family = text_render.pdf_family(line, fonts["scripts"])
            pdf.set_font(family, "", 10.5)
            align = "R" if family != "DejaVu" and text_render.is_rtl_line(line) else "L"
            pdf.multi_cell(0, 5.5 if family == "DejaVu" else 6.5, line or " ", align=align, new_x="LMARGIN",
                           new_y="NEXT")
        for png in message["qr"]:
            if pdf.get_y() > pdf.h - 60:
                pdf.add_page()
            pdf.image(io.BytesIO(png), x=pdf.l_margin, w=40)
        pdf.ln(3)
    return bytes(pdf.output())


def _width(draw, text, font):
    """
    The width of a text in pixels: Pillow for Latin / Greek / Cyrillic, the script's own font otherwise.

    Inputs:
        draw (ImageDraw.ImageDraw): For measuring.
        text (str):                 The text.
        font (ImageFont):           The Latin font.

    Returns:
        float: The width.
    """
    if text_render.needs_shaping(text):
        return text_render.measure(text, getattr(font, "size", 26))
    return draw.textlength(text, font=font)


def _wrap_pixels(draw, text, font, width):
    """
    Break text into lines that fit a width in pixels.

    Inputs:
        draw (ImageDraw.ImageDraw): For measuring.
        text (str):                 The text.
        font (ImageFont):           The font.
        width (int):                The width in pixels.

    Returns:
        list[str]: The lines.
    """
    lines = []
    for paragraph in text.split("\n"):
        words, line = paragraph.split(" "), ""
        for word in words:
            trial = f"{line} {word}" if line else word
            if _width(draw, trial, font) <= width:
                line = trial
                continue
            if line:
                lines.append(line)
            while _width(draw, word, font) > width and len(word) > 1:   # very long words are cut
                cut = len(word)
                while cut > 1 and _width(draw, word[:cut], font) > width:
                    cut -= 1
                lines.append(word[:cut])
                word = word[cut:]
            line = word
        lines.append(line)
    return lines


def to_images(chat, messages, fmt="png"):
    """
    Picture pages (A4 shape, 1240 x 1754 pixels) in the chat's look.

    Inputs:
        chat (dict): The chat.
        messages (list[dict]): Prepared messages.
        fmt (str): "png" or "jpeg".

    Returns:
        list[bytes]: One file per page.
    """
    from PIL import Image, ImageDraw, ImageFont

    c = _colours(chat)
    width, height, margin = 1240, 1754, 60
    try:
        font = ImageFont.truetype(str(FONT_REGULAR), 26)
        bold = ImageFont.truetype(str(FONT_BOLD), 27)
        big = ImageFont.truetype(str(FONT_BOLD), 46)
    except Exception:
        font = bold = big = ImageFont.load_default()
    pages, page, draw, y = [], None, None, 0

    def new_page():
        """Start a page with the header band. Inputs: None. Returns: None."""
        nonlocal page, draw, y
        page = Image.new("RGB", (width, height), _rgb(c["bg"]))
        draw = ImageDraw.Draw(page)
        top = _rgb(c["hero"][0])
        draw.rectangle([0, 0, width, 150], fill=top)
        draw.rectangle([0, 150, width, 158], fill=_rgb(c["hero"][2]))
        draw.text((margin, 30), no_emoji(chat["title"])[:40], font=big, fill=(255, 255, 255))
        draw.text((margin, 96), no_emoji(f"{chat['role'] or 'assistant'} · {chat['exported']}")[:70], font=font,
                  fill=(255, 255, 255))
        pages.append(page)
        y = 190

    new_page()
    line_height = 36
    for message in messages:
        text = no_emoji(plain_text(message["text"]) if message["who"] != "command" else message["text"]) or " "
        lines = _wrap_pixels(draw, text, font, width - 2 * margin - 40)
        qr_height = 220 * len(message["qr"])
        position = 0
        while position < len(lines) or position == 0:
            room = (height - 60 - y - 70) // line_height
            if room < 2:
                new_page()
                continue
            chunk = lines[position:position + room]
            box = 50 + line_height * len(chunk) + 20
            draw.rounded_rectangle([margin, y, width - margin, y + box], radius=18, fill=_rgb(c["surface"]),
                                   outline=_rgb(c["border"]), width=2)
            if message["who"] == "user":
                draw.rectangle([margin, y + 8, margin + 8, y + box - 8], fill=_rgb(c["accent"]))
            draw.text((margin + 24, y + 12), no_emoji(_speaker(message)), font=bold,
                      fill=_rgb(c["accent"] if not c["dark"] else c["text"]))
            for number, line in enumerate(chunk):
                where = (margin + 24, y + 52 + number * line_height)
                shaped = text_render.shaped_line(line, 26, _rgb(c["text"])) if text_render.needs_shaping(line) else None
                if shaped is not None:                 # Indian scripts, Urdu, CJK ...: drawn by resvg
                    left = where[0] if not text_render.is_rtl_line(line) else width - margin - 24 - shaped.width
                    page.paste(shaped, (left, where[1] - 10), shaped)
                else:
                    draw.text(where, line, font=font, fill=_rgb(c["text"]))
            y += box + 18
            position += len(chunk)
            if not chunk:
                break
        for png in message["qr"]:
            if y + 220 > height - 40:
                new_page()
            try:
                picture = Image.open(io.BytesIO(png)).convert("RGB").resize((200, 200), Image.NEAREST)
                page.paste(picture, (margin + 24, y))
            except Exception:
                pass
            y += 220
        if qr_height:
            y += 10
    out = []
    for picture in pages:
        buffer = io.BytesIO()
        picture.save(buffer, format="PNG" if fmt == "png" else "JPEG", quality=92)
        out.append(buffer.getvalue())
    return out


# ---------------------------------------------------------------------------
# The one entry point
# ---------------------------------------------------------------------------
def export(chat, fmt, hide_secrets=True):
    """
    Build a download of a chat.

    Inputs:
        chat (dict):         A chat from make_chat().
        fmt (str):           A FORMATS key ("pdf", "docx", "xlsx", "png", "jpeg", "pptx", "html", "md", "txt",
                             "csv", "json"; "jpg" and "markdown" are accepted too).
        hide_secrets (bool): Leave out generated passwords and PINs (default True).

    Returns:
        tuple[bytes, str, str]: (file bytes, file name, MIME type). Pictures over several pages come as a
                                .zip of page_01.png, page_02.png ...

    Raises:
        ToolboxError: For an unknown format, an empty chat or a file that cannot be built.
    """
    fmt = {"jpg": "jpeg", "markdown": "md", "text": "txt", "word": "docx", "excel": "xlsx",
           "powerpoint": "pptx", "htm": "html"}.get(str(fmt or "").lower().lstrip("."), str(fmt or "").lower())
    if fmt not in FORMATS:
        raise ToolboxError(f"Unknown format '{fmt}'. Choose one of: {', '.join(FORMATS)}.")
    if not chat or not chat.get("messages"):
        raise ToolboxError("There is nothing to download yet - the chat is empty.")
    messages = prepared(chat, hide_secrets)
    builders = {"txt": to_txt, "md": to_md, "csv": to_csv, "json": to_json, "html": to_html, "docx": to_docx,
                "xlsx": to_xlsx, "pptx": to_pptx, "pdf": to_pdf}
    try:
        if fmt in ("png", "jpeg"):
            pages = to_images(chat, messages, fmt)
            if len(pages) == 1:
                return pages[0], file_name(chat, fmt), FORMATS[fmt][2]
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
                for number, data in enumerate(pages, 1):
                    archive.writestr(f"page_{number:02d}.{FORMATS[fmt][1]}", data)
            return buffer.getvalue(), file_name(chat, fmt, many_pages=True), "application/zip"
        return builders[fmt](chat, messages), file_name(chat, fmt), FORMATS[fmt][2]
    except ToolboxError:
        raise
    except Exception as error:
        raise ToolboxError(f"Could not build the {fmt.upper()} file: {type(error).__name__}: {error}") from error


def save(chat, fmt, folder, hide_secrets=True):
    """
    Build a download and write it to a folder (used by the terminal's /export).

    Inputs:
        chat (dict):          A chat.
        fmt (str):            A FORMATS key.
        folder (str | Path):  Where to write (created when missing).
        hide_secrets (bool):  Leave out generated passwords and PINs.

    Returns:
        Path: The written file.

    Raises:
        ToolboxError: If the file cannot be built or written.
    """
    data, name, _ = export(chat, fmt, hide_secrets)
    try:
        target = Path(folder)
        target.mkdir(parents=True, exist_ok=True)
        path = target / name
        path.write_bytes(data)
        return path
    except OSError as error:
        raise ToolboxError(f"Could not save the file: {error}") from error
