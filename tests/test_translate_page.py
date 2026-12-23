"""
tests/test_translate_page.py

Tests for the Vedic theme, the Rishi and the अनुवाद (Anuvāda) page (with a stand-in AI, no network):
  - toolbox/vedic_theme.py: the dawn ("rishi") and dusk ("vedic_night") looks pass every contrast rule; the
    palm-leaf, lotus and mandala patterns; the OM-in-a-lotus emblem and the diya are valid SVG (the diya stops
    for reduced motion); the motto of the day; the header shows only fixed text; page styles load the fonts of
    the Indian scripts; the header shows the name in Devanagari only
  - the Rishi: avatar theme (all 7 expressions, PNG), detected from "guru", "sage", "rishi"; the Rishi role in
    the everyday roles, its persona (tone only) and its emblem
  - webui/indic_fonts.py: lang codes, right-to-left Urdu, script fonts, HTML escaping
  - app.py + app_pages/translate.py (Streamlit AppTest): the page is in the navigation as अनुवाद; only the
    Translate and Script converter tabs; the Vedic look and header; translating into two languages (cards with
    the right fonts, romanised line, Copy box, downloads, history); the dusk switch; options (quality check);
    ⇄ swap; errors (no text, no target, no AI); Urdu is not offered (not in the lists, typed or detected Urdu
    is refused without an AI call); the script converter (detect, convert to Tamil and Ol Chiki; Perso-Arabic
    for Kashmiri and Sindhi; no Numbers section); rules first: a known verse answered by the rules (no AI call,
    no "Mark as correct"), the word-meaning table and word-by-word line for Sanskrit, the AI given the word
    analysis, "Mark as correct" and the approved translation used next time without the AI, text / Word / PDF
    downloads, translating an uploaded file

How to run (from any folder):  python tests/test_translate_page.py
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

import base64
import datetime
import json
import os
import re
import shutil
import sys
import tempfile
import xml.dom.minidom
from pathlib import Path
from types import SimpleNamespace as NS

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_anuvada_test_")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(DB_FOLDER) / 'anuvada.db').as_posix()}")
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ai_provider as ap, avatar, hero_themes, personas, role_themes as rt, vedic_theme as vt
from webui import indic_fonts

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
WORDS = {"Tamil": "வணக்கம் நண்பரே", "Hindi": "नमस्ते दोस्त", "French": "Bonjour l'ami", "English": "Hello friend",
         "Urdu": "سلام دوست"}
ALL_REQUESTS = []                 # every request any stand-in AI client received (to prove "no AI call")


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


def valid_svg(text):
    """
    Whether a text is well-formed SVG.

    Inputs:
        text (str): The SVG markup.

    Returns:
        bool: True when it parses as XML with an <svg> root.
    """
    try:
        return xml.dom.minidom.parseString(text).documentElement.tagName == "svg"
    except Exception:
        return False


class TranslatorClient:
    """
    A stand-in OpenAI client that answers translation requests with JSON.

    Inputs (constructor):
        None.

    Output:
        An object with .chat.completions.create(...).
    """

    def __init__(self):
        """Set up the stand-in. Inputs: None. Returns: None."""
        self.requests = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one request: a translation in the language named in the system message.

        Inputs:
            model (str | None):    Ignored.
            messages (list[dict]): The chat messages.
            **options:             Ignored.

        Returns:
            object: A chat-completion-like response.
        """
        self.requests.append(messages)
        ALL_REQUESTS.append(messages)
        system = messages[0]["content"]
        if "identify languages" in system:
            first = re.search(r"Likely: ([^,]+)", messages[-1]["content"])
            content = json.dumps({"language": first.group(1).strip() if first else "English"})
        else:
            target = re.search(r"into (\w+)", system).group(1)
            content = json.dumps({"translation": WORDS.get(target, "Hallo"), "notes": ""}, ensure_ascii=False)
        return NS(choices=[NS(message=NS(content=content, tool_calls=None))], model="gpt-4.1-mini",
                  usage=NS(prompt_tokens=5, completion_tokens=5, total_tokens=10))


def make_chain():
    """
    A real ProviderChain whose OpenAI provider uses the stand-in client.

    Inputs:
        None.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    provider = ap.Provider("openai", "https://api.openai.com/v1", "sk-test-not-real-1234567890", "gpt-4.1-mini",
                           client=TranslatorClient())
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=50_000)


def html_on_page(at):
    """
    All st.html blocks on the page, joined.

    Inputs:
        at (AppTest): The running app.

    Returns:
        str: The HTML.
    """
    return "\n".join(str(getattr(e, "value", "") or getattr(e, "body", "")) for e in at.html)


def button(at, label):
    """
    Find a button by its label.

    Inputs:
        at (AppTest): The running app.
        label (str):  The label.

    Returns:
        object: The button element.
    """
    return next(b for b in at.button if b.label == label)


try:
    # ---------------- Vedic theme ----------------
    vt.register()
    for key in ("rishi", "vedic_night"):
        check(f"{key} contrast", rt.check_theme(rt.get_theme(key)), [])
    check("dusk is dark", rt.get_theme("vedic_night")["dark"], True)
    check("dawn pattern", rt.get_theme("rishi")["pattern"], "palm_leaf")
    check("look switch", (vt.look_for("dawn"), vt.look_for("dusk"), vt.look_for("x")), ("rishi", "vedic_night", "rishi"))
    check("everyday keys skip extra looks", "vedic_night" in rt.theme_keys(), False)
    check("26 everyday looks = avatar themes", rt.theme_keys(), list(avatar.THEMES))
    css = rt.css("rishi")
    check("dawn css: pattern + font", "data:image/svg+xml" in css and "Tiro+Devanagari+Sanskrit" in css, True)
    check("dusk css colours", rt.get_theme("vedic_night")["bg"] in rt.css("vedic_night"), True)
    for kind in vt.PATTERN_KINDS:
        check(f"pattern {kind}", vt.pattern_uri(kind, "#B4530A").startswith("data:image/svg+xml;base64,"), True)
    check("unknown pattern", vt.pattern_uri("x", "#000000"), "")
    check("emblem svg", (valid_svg(vt.emblem_svg()), "ॐ" in vt.emblem_svg(), valid_svg(vt.emblem_svg(64, True))),
          (True, True, True))
    diya = vt.diya_svg()
    check("diya svg + reduced motion", (valid_svg(diya), "prefers-reduced-motion" in diya), (True, True))
    check("still diya", "animation" in vt.diya_svg(animated=False), False)
    check("motto rotates", vt.motto(datetime.date(2026, 1, 1)) != vt.motto(datetime.date(2026, 1, 2)), True)
    check("motto fields", sorted(vt.motto()), ["iast", "meaning", "source", "text"])
    header = vt.header_html()
    check("header", ("अनुवाद" in header, "Anuvāda" in header, vt.motto()["meaning"] in header), (True, False, True))
    page_css = vt.page_css(True)
    check("page css fonts", all(name in page_css for name in ("Noto+Sans+Tamil", "Noto+Sans+Ol+Chiki",
                                                              "Noto+Nastaliq+Urdu")), True)
    check("page css double border", "double" in page_css, True)
    # the mantra watermark and the new look
    check("mantras", (vt.mantra()["name"], vt.mantra(True)["name"]), ("Gāyatrī mantra", "Śānti mantra"))
    check("Gāyatrī lines", vt.mantra()["lines"][0], "ॐ भूर्भुवः स्वः")
    for dark in (False, True):
        look = rt.get_theme(vt.look_for("dusk" if dark else "dawn"))
        mark = vt.watermark_colour(dark)
        name = "dusk" if dark else "dawn"
        check(f"{name}: text on the mantra >= 7:1", rt.contrast_ratio(look["text"], mark) >= 7, True)
        check(f"{name}: captions and links on the mantra >= 4.5:1",
              min(rt.contrast_ratio(look[k], mark) for k in ("muted", "link")) >= 4.5, True)
        check(f"{name}: the mantra is faint", 1.05 <= rt.contrast_ratio(mark, look["bg"]) <= 1.35, True)
        under_card = rt.mix(look["surface"], mark, 1 - vt.CARD_OPACITY)
        check(f"{name}: card text over the mantra", (rt.contrast_ratio(look["text"], under_card) >= 7,
                                                     rt.contrast_ratio(look["link"], under_card) >= 4.5), (True, True))
        css_mark = vt.watermark_css(dark)
        check(f"{name}: watermark css", (vt.mantra(dark)["lines"][-1] in css_mark, "pointer-events:none" in css_mark,
                                         '/ ""' in css_mark, "position:fixed" in css_mark), (True, True, True, True))
    check("watermark in page css", vt.mantra()["lines"][1] in vt.page_css(False), True)
    check("watermark can be left out", vt.mantra()["lines"][1] in vt.page_css(False, watermark=False), False)
    check("css string escapes", vt._css_string('a"b\\c\nd'), '"a\\"b\\\\c\\A d"')
    check("toran and lotus shade", (valid_svg(base64.b64decode(vt.toran_uri().split(",")[1]).decode()),
                                    "toran" not in header, vt.toran_uri()[:26] in header,
                                    vt.lotus_shade_uri()[:26] in header), (True, True, True, True))
    lotus_svg = base64.b64decode(vt.lotus_shade_uri().split(",")[1]).decode()
    check("lotus shade only darkens", ("#000000" in lotus_svg, "#FFFFFF" in lotus_svg.upper()), (True, False))
    note = vt.mantra_note_html(True)
    check("mantra note", ("Śānti mantra" in note, "Taittirīya" in note, "Peace, peace, peace" in note),
          (True, True, True))

    # ---------------- the Rishi ----------------
    for expression in avatar.EXPRESSIONS:
        check(f"rishi avatar {expression}", valid_svg(avatar.make_avatar(theme="rishi", expression=expression)), True)
    if avatar.PNG_AVAILABLE:
        png = avatar.avatar_png(avatar.make_avatar(theme="rishi", animated=False), size=96)
        check("rishi png", png[:8], b"\x89PNG\r\n\x1a\n")
    for role in ("a wise guru", "a Vedic sage", "a Rishi, a calm and wise Vedic sage", "a yogi"):
        check(f"theme for {role!r}", avatar.detect_theme(role), "rishi")
    check("rishi everyday role", personas.EXTRA_ROLES["rishi"][3], "rishi")
    rishi_role = personas.EXTRA_ROLES["rishi"][2]
    check("rishi avatar theme", personas.avatar_theme_for(rishi_role), "rishi")
    persona = personas.persona_instruction(rishi_role)
    check("rishi persona: tone only", ("Namaste" in persona, "tools" in persona), (True, True))
    check("no persona for a chef", personas.persona_instruction("a chef"), "")
    check("rishi emblem = OM lotus", "ॐ" in hero_themes.logo_svg(rishi_role, "rishi"), True)
    check("rishi look", hero_themes.look_key(rishi_role, "rishi"), "rishi")

    # ---------------- indic fonts ----------------
    check("lang codes", [indic_fonts.lang_code(k) for k in ("tamil", "santali", "manipuri", "", "x")],
          ["ta", "sat", "mni", "und", "und"])
    urdu = indic_fonts.text_html("<b>سلام</b>", "urdu")
    check("urdu rtl + nastaliq + escaped", ('dir="rtl"' in urdu, "Nastaliq" in urdu, "&lt;b&gt;" in urdu),
          (True, True, True))
    check("script font", "Ol Chiki" in indic_fonts.text_html("ᱥᱟ", "ol_chiki"), True)
    card = indic_fonts.card_html({"label": "<i>Tamil</i>", "target": "tamil", "text": "வணக்கம்", "romanised": "vanakkam",
                                  "engines": ["OpenAI"]})
    check("card", ("&lt;i&gt;" in card, "vanakkam" in card, 'lang="ta"' in card), (True, True, True))

    # ---------------- the Anuvāda page ----------------
    from streamlit.testing.v1 import AppTest
    from toolbox import auth, database
    at = AppTest.from_file(APP_FILE, default_timeout=90)
    at.session_state["_test_chain"] = make_chain()
    at.session_state["user"] = auth.public_user(database.create_user("anuvada@example.com", is_verified=True))
    at.run()
    at.switch_page("app_pages/translate.py").run()
    check("page runs", [e.value for e in at.exception], [])
    page = html_on_page(at)
    check("vedic look", rt.get_theme("rishi")["bg"] in page and "palm-card" in page, True)
    check("header", "अनुवाद" in page and "Anuvāda" not in page, True)
    check("page name in Devanagari", 'title="अनुवाद"' in Path(APP_FILE).read_text(encoding="utf-8"), True)
    labels = [t.label for t in at.tabs]
    check("three tabs", [l for l in labels if l[0] in "🪔📜🔤🎯📚🔁❓"],
          ["🪔 Translate", "❓ Ask, one by one", "🔁 Script converter"])
    check("no Urdu under To", "urdu" in at.multiselect(key="anuvada_to").options, False)
    check("no Urdu under From", "urdu" in at.selectbox(key="anuvada_from").options, False)
    check("no Numbers section", any(t.key == "anuvada_number" for t in at.text_input), False)
    check("watermark toggle on", at.toggle(key="anuvada_watermark").value, True)
    check("Gāyatrī behind the page", "तत्सवितुर्वरेण्यं" in html_on_page(at), True)
    check("mantra named at the bottom", "Gāyatrī mantra" in html_on_page(at), True)
    at.toggle(key="anuvada_watermark").set_value(False).run()
    check("watermark switched off", ("तत्सवितुर्वरेण्यं" in html_on_page(at), "Gāyatrī mantra" in html_on_page(at)),
          (False, False))
    at.toggle(key="anuvada_watermark").set_value(True).run()
    asked = len(ALL_REQUESTS)
    at.text_area(key="anuvada_text").set_value("Hello friend")
    at.multiselect(key="anuvada_to").set_value(["Urdu"])
    button(at, "Translate").click().run()
    check("typed Urdu refused", any("not offered" in w.value for w in at.warning), True)
    at.text_area(key="anuvada_text").set_value("میں آج بازار جا رہا ہوں اور شام کو واپس آؤں گا۔ آپ کیسے ہیں؟")
    at.multiselect(key="anuvada_to").set_value(["hindi"])
    button(at, "Translate").click().run()
    check("Urdu text refused", any("looks like Urdu" in w.value for w in at.warning), True)
    check("no AI call for Urdu", len(ALL_REQUESTS), asked)
    check("nothing translated", at.session_state["anuvada_history"], [])
    at.text_area(key="anuvada_text").set_value("")
    button(at, "Translate").click().run()
    check("empty text warning", any("Type the text" in w.value for w in at.warning), True)
    at.text_area(key="anuvada_text").set_value("Hello friend, how are you today?")
    at.multiselect(key="anuvada_to").set_value(["hindi", "tamil"])
    at.checkbox(key="anuvada_check").check()
    button(at, "Translate").click().run()
    check("no errors after translating", [e.value for e in at.exception], [])
    result = at.session_state["anuvada_result"]
    check("two results", [r["target"] for r in result["results"]], ["hindi", "tamil"])
    page = html_on_page(at)
    check("cards", ("नमस्ते दोस्त" in page, "வணக்கம் நண்பரே" in page, 'lang="ta"' in page), (True, True, True))
    check("romanised line", "namaste dost" in page, True)
    check("quality check shown", any("Back into English" in str(c.value) for c in at.caption), True)
    check("copy boxes", sum(1 for c in at.code if c.value in ("नमस्ते दोस्त", "வணக்கம் நண்பரே")), 2)
    check("history", len(at.session_state["anuvada_history"]), 1)
    check("downloads: PDF only", [d.label for d in at.get("download_button")], ["Download PDF"])
    check("source caption", any("From **English**" in str(c.value) for c in at.caption), True)

    at.segmented_control(key="anuvada_time").set_value("dusk").run()
    check("Śānti mantra at dusk", ("सह वीर्यं करवावहै" in html_on_page(at), "तत्सवितुर्वरेण्यं" in html_on_page(at)), (True, False))
    check("dusk look", rt.get_theme("vedic_night")["bg"] in html_on_page(at), True)

    at.multiselect(key="anuvada_to").set_value(["hindi"])
    at.checkbox(key="anuvada_check").uncheck()
    button(at, "Translate").click().run()
    at.button(key="anuvada_swap").click().run()
    check("swap: text", at.session_state["anuvada_text"], "नमस्ते दोस्त")
    check("swap: languages", (at.session_state["anuvada_from"], at.session_state["anuvada_to"]),
          ("hindi", ["english"]))
    at.multiselect(key="anuvada_to").set_value([])
    button(at, "Translate").click().run()
    check("no target warning", any("Choose at least one" in w.value for w in at.warning), True)

    # ---------------- script converter ----------------
    at.text_area(key="anuvada_script_text").set_value("नमस्ते भारत")
    button(at, "Detect the language").click().run()
    check("detect shown", any("Devanagari script" in s.value for s in at.success), True)
    at.selectbox(key="anuvada_script_to").set_value("tamil")
    button(at, "Convert the script").click().run()
    check("tamil shown", "நமஸ்தே பாரத" in html_on_page(at), True)
    check("tamil note", any("aspirated" in str(c.value) for c in at.caption), True)
    at.selectbox(key="anuvada_script_to").set_value("ol_chiki")
    button(at, "Convert the script").click().run()
    check("ol chiki shown", "Noto Sans Ol Chiki" in html_on_page(at), True)
    check("perso-arabic offered for Kashmiri and Sindhi",
          "Perso-Arabic (Kashmiri, Sindhi)" in [at.selectbox(key="anuvada_script_to").format_func(o)
                                                for o in at.selectbox(key="anuvada_script_to").options], True)
    at.text_area(key="anuvada_script_text").set_value("میں آج بازار جا رہا ہوں اور شام کو واپس آؤں گا۔")
    button(at, "Detect the language").click().run()
    check("detected Urdu is not named as offered", any("not offered" in i.value for i in at.info), True)
    check("no errors at the end", [e.value for e in at.exception], [])

    # ---------------- rules first on the page ----------------
    from toolbox.anuvada import sanskrit as rules_sanskrit
    at.text_area(key="anuvada_text").set_value("सत्यमेव जयते")
    at.selectbox(key="anuvada_from").set_value("sanskrit")
    at.multiselect(key="anuvada_to").set_value(["english"])
    asked = len(ALL_REQUESTS)
    button(at, "Translate").click().run()
    check("verse: no AI call", len(ALL_REQUESTS), asked)
    check("verse: answered by the rules", any("Worked out by rules" in str(c.value) for c in at.caption), True)
    check("verse: no 'Mark as correct' for rule answers", at.button(key="anuvada_approve_0").disabled, True)
    check("verse: one download (PDF)", len(at.get("download_button")), 1)
    at.text_area(key="anuvada_text").set_value("रामो वनं गच्छति")
    button(at, "Translate").click().run()
    check("sentence: translated by the AI", any("Translated by" in str(c.value) for c in at.caption), True)
    if rules_sanskrit.ready():
        table = next((df for df in at.dataframe if "stem / root" in df.value.columns), None)
        check("word-meaning table", table is not None and "forest" in table.value["meaning"].tolist(), True)
        check("word by word line", any("Word by word: Rāma | forest | to go" in str(c.value) for c in at.caption), True)
        system = ALL_REQUESTS[-1][0]["content"]
        check("the AI got the word analysis", "Word analysis by rules" in system, True)
    at.button(key="anuvada_approve_0").click().run()
    from toolbox import database as page_database
    kept = page_database.list_translation_memory()
    check("marked as correct", (kept[0]["source"], kept[0]["target"], kept[0]["source_text"]),
          ("sanskrit", "english", "रामो वनं गच्छति"))
    asked = len(ALL_REQUESTS)
    button(at, "Translate").click().run()
    check("approved translation used, no AI call", (len(ALL_REQUESTS), any("approved translation" in str(c.value)
                                                                           for c in at.caption)), (asked, True))
    at.segmented_control(key="anuvada_mode").set_value("file").run()
    at.file_uploader(key="anuvada_file").set_value(("letter.txt", b"Hello friend", "text/plain")).run()
    check("file read", (at.session_state["anuvada_upload"]["name"], at.session_state["anuvada_upload"]["text"]),
          ("letter.txt", "Hello friend"))
    check("file caption", any("letter.txt · 12 characters" in str(c.value) for c in at.caption), True)
    at.multiselect(key="anuvada_to").set_value(["hindi"])
    at.selectbox(key="anuvada_from").set_value("auto")
    button(at, "Translate").click().run()
    check("file translated", at.session_state["anuvada_result"]["results"][0]["text"], "नमस्ते दोस्त")
    check("download named after the file", at.session_state["anuvada_last_name"], "letter_translated")
    at.segmented_control(key="anuvada_mode").set_value("type").run()
    check("no errors after the rules checks", [e.value for e in at.exception], [])

    # ---------------- no AI configured ----------------
    at2 = AppTest.from_file(APP_FILE, default_timeout=90)
    at2.session_state["user"] = at.session_state["user"]
    at2.run()
    at2.session_state["chain"] = None
    at2.switch_page("app_pages/translate.py").run()
    at2.text_area(key="anuvada_text").set_value("Good evening, my dear friend")   # never translated before
    button(at2, "Translate").click().run()
    check("no AI message", any("not configured" in e.value for e in at2.error), True)

    # ---------------- every script at once (no AI configured: rules only) ----------------
    button(at2, "Try a śloka (Bhagavad Gītā 2.47)").click().run()
    check("sample śloka", at2.session_state["anuvada_script_text"].startswith("कर्मण्येवाधिकारस्ते"), True)
    at2.button(key="anuvada_convert_all").click().run()
    every = at2.session_state["anuvada_all_result"]
    check("every script: 43 cards, none failed", (len(every["results"]),
                                                   [r["key"] for r in every["results"] if r.get("error")]), (43, []))
    page_html = html_on_page(at2)
    check("every script: Tamil, Greek, katakana, Brahmi on the page",
          all(part in page_html for part in ("கர்மண்யேவாதிகாரஸ்தே", "Greek", "Japanese (katakana)", "Brahmi")), True)
    check("every script: four groups", [t.label for t in at2.tabs if "(" in t.label],
          ["21 Indian languages (14)", "Old Indian scripts (7)", "Scripts of other countries (17)",
           "Latin letters (romanisations) (5)"])
    check("every script: download", any(d.key == "anuvada_all_download" for d in at2.get("download_button")), True)
    at2.selectbox(key="anuvada_script_to").set_value("greek")
    button(at2, "Convert the script").click().run()
    check("one foreign script", "καρμανιηβᾱ" in html_on_page(at2), True)
    at2.text_area(key="anuvada_script_text").set_value("abc " * 1500)
    at2.button(key="anuvada_convert_all").click().run()
    check("every script: too long refused", any("5,000 characters" in e.value for e in at2.error), True)
    check("no errors in the script converter", [e.value for e in at2.exception], [])

    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    shutil.rmtree(DB_FOLDER, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
