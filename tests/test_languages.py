"""
tests/test_languages.py

Tests for the language foundations (toolbox/languages):
  - the registry: all 22 Indian languages of the Eighth Schedule (the 21 asked for + Urdu), English, Russian,
    Chinese (Simplified and Traditional), Japanese, French, the other world languages and India's neighbours;
    every entry complete; native names written in the language's own script; codes; review status
  - find_language: English names, native names, ISO and FLORES codes, aliases ("Bangla", "oriya", "meitei",
    "Farsi"), close-match hints for typos; labels; right-to-left languages; the printable summary
  - scripts: Unicode ranges, script runs, digits, sentence ends, direction
  - numbers: native digits for each script, digits back to 0-9, Indian grouping, numbers in words
    (English and Hindi, Indian system), errors
  - fonts: every bundled Indian font is present and is a real font file; the font for each language;
    Google Fonts addresses; parallel downloads with a stand-in network (success, a broken file, a failure
    that does not stop the others, files written safely), ensure_font

How to run (from any folder):  python tests/test_languages.py
It needs no network and prints "FAILURES: 0" when everything passes.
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

import io
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ToolboxError
from toolbox import languages as langs
from toolbox.languages import fonts, numbers, scripts

fails = 0
REQUESTED = ["assamese", "bengali", "bodo", "dogri", "gujarati", "hindi", "kannada", "kashmiri", "konkani",
             "maithili", "malayalam", "manipuri", "marathi", "nepali", "odia", "punjabi", "sanskrit", "santali",
             "sindhi", "tamil", "telugu"]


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


def raises(label, function, *args):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):        Name of the check.
        function (callable): The function.
        *args:               Its arguments.

    Returns:
        str: The error message ("" when no error was raised - then a failure is counted).
    """
    try:
        function(*args)
    except ToolboxError as error:
        return str(error)
    check(label, "no error", "ToolboxError")
    return ""


class FakeResponse(io.BytesIO):
    """
    A stand-in for an HTTP response (a readable body that works with "with").

    Inputs:
        data (bytes): The body.

    Output:
        An object with read() and context-manager support.
    """

    def __enter__(self):
        """Return self for "with". Inputs: None. Returns: FakeResponse."""
        return self

    def __exit__(self, *exc):
        """Close the body. Inputs: exception details (ignored). Returns: False."""
        self.close()
        return False


try:
    # ---------------- registry ----------------
    indian = [row["key"] for row in langs.languages("indian")]
    check("22 Indian languages", len(indian), 22)
    check("all 21 requested languages present", [key for key in REQUESTED if key not in indian], [])
    check("Urdu added", "urdu" in indian, True)
    world = {row["key"] for row in langs.languages("world")}
    for key in ("english", "russian", "chinese_simplified", "chinese_traditional", "japanese", "french",
                "spanish", "german", "arabic", "korean"):
        check(f"world language {key}", key in world, True)
    check("neighbours", sorted(row["key"] for row in langs.languages("neighbour")),
          ["burmese", "dzongkha", "pashto", "sinhala", "tibetan"])
    check("order: Indian first", langs.languages()[0]["group"], "indian")
    for row in langs.languages():
        key = row["key"]
        for field in ("name", "native", "iso3", "flores", "scripts", "family", "group", "review"):
            check(f"{key}: {field}", bool(row.get(field)), True)
        check(f"{key}: scripts known", all(s in scripts.SCRIPTS for s in row["scripts"]), True)
        main = row["scripts"][0]
        expected = scripts.SCRIPTS[main].get("variant_of", main)
        got = scripts.main_script(row["native"])
        if key == "japanese":
            expected = "han"                              # 日本語 is written in kanji
        check(f"{key}: native name in its own script", got, expected)
    check("review status values", {row["review"] for row in langs.languages()}, {"standard", "needs review"})
    check("low-resource languages flagged", all(langs.LANGUAGES[k]["review"] == "needs review"
                                                for k in ("bodo", "santali", "dogri", "manipuri")), True)

    # ---------------- finding languages ----------------
    for name, key in (("Tamil", "tamil"), ("தமிழ்", "tamil"), ("ta", "tamil"), ("tam_Taml", "tamil"),
                      ("Bangla", "bengali"), ("oriya", "odia"), ("meitei", "manipuri"), ("ᱥᱟᱱᱛᱟᱲᱤ", "santali"),
                      ("Farsi", "persian"), ("chinese", "chinese_simplified"), ("zh-TW", "chinese_traditional"),
                      ("  HINDI ", "hindi"), ("Manipuri (Meitei)", "manipuri"), ("Chinese (Traditional)",
                                                                                   "chinese_traditional")):
        check(f"find {name!r}", langs.find_language(name), key)
    check("unknown language", langs.find_language("klingon"), None)
    check("empty name", langs.find_language(None), None)
    message = raises("require unknown", langs.require_language, "Tamill")
    check("typo hint", "Tamil" in message, True)
    check("require ok", langs.require_language("bengali"), "bengali")
    check("language()", langs.language("Bangla")["key"], "bengali")
    check("label native + English", langs.label("tamil"), "தமிழ் · Tamil")
    check("label English", langs.label("english"), "English")
    check("label unknown", langs.label("xx"), "xx")
    check("rtl", [k for k in ("urdu", "kashmiri", "sindhi", "hindi", "arabic", "hebrew", "english")
                  if langs.is_rtl(k)], ["urdu", "kashmiri", "sindhi", "arabic", "hebrew"])
    summary = langs.summary()
    check("summary groups", all(part in summary for part in ("Indian languages (22)", "World languages",
                                                             "India's neighbours")), True)
    check("summary review note", "needs native-speaker review" in summary, True)

    # ---------------- scripts ----------------
    check("script of क", scripts.script_of_char("क"), "devanagari")
    check("script of ᱥ", scripts.script_of_char("ᱥ"), "ol_chiki")
    check("script of ꯃ", scripts.script_of_char("ꯃ"), "meetei_mayek")
    check("script of Tirhuta", scripts.script_of_char("\U000114A7"), "tirhuta")
    check("danda is shared", scripts.script_of_char("।"), "")
    check("digit has no script", scripts.script_of_char("5"), "")
    text = "नमस्ते, Ram! ভালো 123"
    runs = scripts.script_runs(text)
    check("runs join back", "".join(piece for _, piece in runs), text)
    check("runs scripts", [key for key, _ in runs], ["devanagari", "latin", "bengali"])
    check("counts", scripts.script_counts("abc क"), {"latin": 3, "devanagari": 1})
    check("digits Devanagari", scripts.digits_of("devanagari"), "०१२३४५६७८९")
    check("digits Ol Chiki", scripts.digits_of("ol_chiki")[:3], "᱐᱑᱒")
    ends = scripts.sentence_ends()
    check("sentence ends", all(mark in ends for mark in "।॥۔。᱾꯫།။"), True)
    check("rtl script", (scripts.is_rtl("perso_arabic"), scripts.is_rtl("tamil")), (True, False))

    # ---------------- numbers ----------------
    for language, expected in (("hindi", "२०२६"), ("bengali", "২০২৬"), ("assamese", "২০২৬"), ("tamil", "௨௦௨௬"),
                               ("santali", "᱒᱐᱒᱖"), ("manipuri", "꯲꯰꯲꯶"), ("urdu", "۲۰۲۶"), ("arabic", "٢٠٢٦"),
                               ("gurmukhi", "੨੦੨੬"), ("english", "2026")):
        check(f"native digits {language}", numbers.to_native_digits(2026, language), expected)
    check("other text kept", numbers.to_native_digits("Page 7 of 10", "marathi"), "Page ७ of १०")
    check("digits back", numbers.to_ascii_digits("२०२६ ௨௦௨௬ ۲۰۲۶ ᱒᱐᱒᱖ ꯲꯰꯲꯶"), "2026 2026 2026 2026 2026")
    check("indian grouping", [numbers.group_indian(n) for n in (999, 1000, 123456, 1234567, -10000000)],
          ["999", "1,000", "1,23,456", "12,34,567", "-1,00,00,000"])
    check("international grouping", numbers.group_international(1234567), "1,234,567")
    check("words english", numbers.number_to_words(1234567),
          "twelve lakh thirty-four thousand five hundred sixty-seven")
    check("words english crore", numbers.number_to_words(1234567890),
          "one hundred twenty-three crore forty-five lakh sixty-seven thousand eight hundred ninety")
    check("words hindi", numbers.number_to_words(1234567, "hindi"), "बारह लाख चौंतीस हज़ार पाँच सौ सड़सठ")
    check("words hindi native name", numbers.number_to_words("१०१", "हिन्दी"), "एक सौ एक")
    check("hindi 1-99 complete", len(numbers.HINDI_1_99), 99)
    check("hindi special words", [numbers.number_to_words(n, "hindi") for n in (0, 49, 79, 99, 10 ** 7)],
          ["शून्य", "उनचास", "उन्यासी", "निन्यानवे", "एक करोड़"])
    check("negative", numbers.number_to_words(-45), "minus forty-five")
    raises("words: language not ready", numbers.number_to_words, 5, "kannada")
    check("words tamil", numbers.number_to_words(21, "tamil"), "இருபத்தொன்று")
    check("words telugu", numbers.number_to_words(250, "telugu"), "రెండు వందల యాభై")
    raises("words: not a number", numbers.number_to_words, "abc")
    raises("words: too big", numbers.number_to_words, 10 ** 16)
    raises("words: bool", numbers.number_to_words, True)
    raises("digits: unknown language", numbers.to_native_digits, 5, "klingon")

    # ---------------- fonts ----------------
    check("bundled fonts complete", fonts.missing_fonts(bundled_only=True), [])
    for family, data in fonts.FONTS.items():
        if data["bundled"]:
            path = fonts.font_path(family, "Regular")
            check(f"{family} is a font", fonts._is_font(path.read_bytes()[:4]), True)
    check("font licence bundled", (fonts.BUNDLED_DIR / "Noto-OFL.txt").is_file(), True)
    for key in indian:
        files = fonts.font_files(key)
        check(f"{key}: font on this computer", files["regular"] is not None, True)
    check("urdu uses Nastaliq", fonts.family_for("urdu"), "NotoNastaliqUrdu")
    check("sindhi uses Naskh", fonts.family_for("sindhi"), "NotoNaskhArabic")
    check("assamese uses Bengali font", fonts.family_for("assamese"), "NotoSansBengali")
    check("english uses DejaVu", fonts.font_files("english")["family"], "DejaVuSans")
    check("japanese font family", fonts.family_for("japanese"), "NotoSansJP")
    check("traditional chinese font", fonts.family_for("chinese_traditional"), "NotoSansTC")
    url = fonts.google_fonts_url(["tamil", "urdu", "tamil", "english"])
    check("google fonts url", url, "https://fonts.googleapis.com/css2?family=Noto+Sans&family=Noto+Sans+Tamil"
                                    "&family=Noto+Nastaliq+Urdu&display=swap")
    check("css stack", fonts.css_font_stack("santali"), "'Noto Sans Ol Chiki', 'Noto Sans', sans-serif")
    check("css stack latin", fonts.css_font_stack("latin"), "'Noto Sans', sans-serif")
    check("CJK url", fonts.font_url("NotoSansJP", "Variable").endswith("notosansjp/NotoSansJP%5Bwght%5D.ttf"),
          True)

    # parallel downloads with a stand-in network
    temporary = tempfile.mkdtemp(prefix="assistant5_fonts_")
    real_dir = fonts.DOWNLOAD_DIR
    fonts.DOWNLOAD_DIR = Path(temporary)
    active, peak, lock = [0], [0], threading.Lock()

    def fake_open(url, timeout=60):
        """
        Answer a font download: a real-looking font, a broken file for Thai, an error for Hebrew.

        Inputs:
            url (str):     The address.
            timeout (int): Ignored.

        Returns:
            FakeResponse: The body.

        Raises:
            OSError: For the Hebrew font (a network failure).
        """
        with lock:
            active[0] += 1
            peak[0] = max(peak[0], active[0])
        try:
            time.sleep(0.2)
            if "Hebrew" in url:
                raise OSError("network down")
            body = b"<html>not found</html>" if "Thai" in url else b"\x00\x01\x00\x00" + b"\x00" * 100
            return FakeResponse(body)
        finally:
            with lock:
                active[0] -= 1

    jobs = [("NotoSansSinhala", "Regular"), ("NotoSansSinhala", "Bold"), ("NotoSansMyanmar", "Regular"),
            ("NotoSansThai", "Regular"), ("NotoSansHebrew", "Regular")]
    result = fonts.download_fonts(jobs, workers=4, opener=fake_open)
    check("downloaded three", len(result["downloaded"]), 3)
    check("failures reported", sorted(result["failed"]), ["NotoSansHebrew Regular", "NotoSansThai Regular"])
    check("broken file explained", "not a font" in result["failed"]["NotoSansThai Regular"], True)
    check("downloads ran at the same time", peak[0] >= 2, True)
    check("no temporary files left", [p.name for p in Path(temporary).glob("*.tmp")], [])
    check("broken file not saved", fonts.font_path("NotoSansThai", "Regular").is_file(), False)
    again = fonts.download_fonts([("NotoSansSinhala", "Regular")], opener=fake_open)
    check("already present skipped", (again["skipped"], again["downloaded"]), (["NotoSansSinhala Regular"], []))
    check("ensure_font downloads", fonts.ensure_font("burmese", opener=fake_open)["regular"] is not None, True)
    raises("ensure_font failure", fonts.ensure_font, "hebrew", fake_open)
    fonts.DOWNLOAD_DIR = real_dir
    shutil.rmtree(temporary, ignore_errors=True)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
