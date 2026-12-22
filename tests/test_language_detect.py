"""
tests/test_language_detect.py

Tests for automatic language detection (toolbox/languages/detect.py):
  - one sentence in every Indian and world language is detected correctly and with certainty (only
    Indonesian / Malay, which look almost the same in one short sentence, may be called uncertain)
  - hard cases: Punjabi in Shahmukhi, Manipuri in Bengali letters, romanised Hindi, Sanskrit in IAST, Konkani
    in Kannada letters, Maithili in Tirhuta, Kashmiri and Sindhi in Devanagari
  - the reported script (Assamese as the Assamese variant of the Bengali letters, Japanese kana with kanji)
  - mixed text (Hindi with English words), empty text, digits only, a single shared word (uncertain)
  - the AI tie-breaker: used only when unsure, its answer accepted by name, its errors ignored
  - lingua missing: the built-in word lists still detect English, French, Russian and Ukrainian
  - long texts: lingua only sees short samples (lingua 1.3 fails on long texts with current numpy)
  - detect_document and detect_many: paragraph shares, the same results in parallel processes as one by one

How to run (from any folder):  python tests/test_language_detect.py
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
sys.path.insert(0, os.path.join(PROJECT_ROOT, "tests"))
os.chdir(PROJECT_ROOT)
from language_samples import CLOSE_PAIRS, HARD_CASES, SAMPLES
from toolbox.languages import detect as d

fails = 0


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


def main():
    """
    Run every check (inside main() because detect_many starts worker processes, which import this file).

    Inputs:
        None.

    Returns:
        None. Updates the global failure counter.
    """
    # ---------------- every language ----------------
    for key, text in SAMPLES.items():
        result = d.detect(text)
        check(f"{key}: language", result["language"], key)
        if key not in CLOSE_PAIRS:
            check(f"{key}: certain", result["certain"], True)
        check(f"{key}: has letters", result["letters"] > 5, True)
    for label, (key, text, script) in HARD_CASES.items():
        result = d.detect(text)
        check(f"{label}: language", result["language"], key)
        check(f"{label}: script", result["script"], script)
    check("romanised flag", d.detect(HARD_CASES["romanised hindi"][1])["romanised"], True)
    check("not romanised", d.detect(SAMPLES["hindi"])["romanised"], False)

    # ---------------- reported details ----------------
    assamese = d.detect(SAMPLES["assamese"])
    check("assamese script", assamese["script"], "assamese")
    check("assamese native name", assamese["native"], "অসমীয়া")
    check("bengali script", d.detect(SAMPLES["bengali"])["script"], "bengali")
    check("japanese counts kana with kanji", d.detect(SAMPLES["japanese"])["script"], "kana")
    check("simplified vs traditional", (d.detect("这是我们的书")["language"], d.detect("這是我們的書")["language"]),
          ("chinese_simplified", "chinese_traditional"))
    check("method for one-language scripts", d.detect(SAMPLES["tamil"])["method"], "script")
    check("method for rules", d.detect(SAMPLES["marathi"])["method"], "rules")
    marathi = d.detect(SAMPLES["marathi"])
    check("alternatives listed", bool(marathi["alternatives"]) and marathi["alternatives"][0]["language"] != "marathi",
          True)
    check("confidence range", 0 < marathi["confidence"] <= 1, True)

    # ---------------- mixed, empty, uncertain ----------------
    mixed = d.detect("मैं आज office जा रहा हूँ और meeting के बाद घर आऊँगा, क्या आप भी आएँगे?")
    check("mixed main", mixed["language"], "hindi")
    check("mixed part", [(part["language"], part["script"]) for part in mixed["mixed"]], [("english", "latin")])
    for text in ("", "   ", "12345 !! ...", None):
        result = d.detect(text)
        check(f"empty {text!r}", (result["language"], result["certain"], result["method"]), ("", False, "none"))
    single = d.detect("नमस्ते")
    check("one shared word: a guess, not certain", (single["language"], single["certain"]), ("hindi", False))

    # ---------------- AI tie-breaker ----------------
    asked = []

    def fake_ai(text, candidates):
        """
        A stand-in AI that always says Maithili (by its English name).

        Inputs:
            text (str):             The text.
            candidates (list[str]): The best guesses so far.

        Returns:
            str: "Maithili".
        """
        asked.append(candidates)
        return "Maithili"

    result = d.detect("नमस्ते", ai=fake_ai)
    check("ai decides", (result["language"], result["method"], result["certain"]), ("maithili", "ai", True))
    check("ai got candidates", bool(asked and asked[0][0] == "hindi"), True)
    asked.clear()
    d.detect(SAMPLES["marathi"], ai=fake_ai)
    check("ai not asked when certain", asked, [])

    def broken_ai(text, candidates):
        """
        A stand-in AI that fails.

        Inputs:
            text (str): Ignored.
            candidates (list): Ignored.

        Returns:
            None.

        Raises:
            RuntimeError: Always.
        """
        raise RuntimeError("AI down")

    check("ai error ignored", d.detect("नमस्ते", ai=broken_ai)["language"], "hindi")
    check("ai nonsense ignored", d.detect("नमस्ते", ai=lambda t, c: "klingon")["method"], "rules")

    # ---------------- without lingua ----------------
    real = d._lingua_scores
    d._lingua_scores = lambda text, candidates: None
    try:
        for key in ("english", "french", "spanish", "german", "russian", "ukrainian"):
            result = d.detect(SAMPLES[key])
            check(f"{key} without lingua", (result["language"], result["method"]), (key, "words"))
    finally:
        d._lingua_scores = real

    # ---------------- long texts (lingua sees short samples) ----------------
    check("long repeated english", d.detect("Hello friend, mail me at a.b@example.com. " * 80)["language"], "english")
    long_english = " ".join(SAMPLES["english"] for _ in range(3)) + " " + " ".join(
        ["The assistant reads your files and answers with sources.", "Prices are checked against the catalogue.",
         "Every visitor has their own folder and history."] * 10)
    result = d.detect(long_english)
    check("long english", (result["language"], result["method"] in ("lingua", "words")), ("english", True))
    check("samples are short", max(len(x) for x in d._samples(long_english)) <= 300, True)
    check("samples spread", 1 <= len(d._samples(long_english)) <= 5, True)
    check("short text one sample", d._samples("Hi there"), ["Hi there"])

    # ---------------- documents and batches (parallel processes) ----------------
    document = "\n\n".join([SAMPLES["tamil"] * 3, SAMPLES["hindi"], SAMPLES["english"]])
    summary = d.detect_document(document)
    check("document main language", summary["language"], "tamil")
    ranked = [row["language"] for row in summary["languages"]]
    check("document languages (largest share first)", (ranked[0], sorted(ranked)), ("tamil", ["english", "hindi", "tamil"]))
    check("document shares add up", round(sum(row["share"] for row in summary["languages"]), 1), 1.0)
    check("document paragraphs", len(summary["paragraphs"]), 3)
    texts = [SAMPLES[key] * 40 for key in ("hindi", "bengali", "tamil", "urdu", "marathi", "english", "santali",
                                           "punjabi", "konkani")]
    one_by_one = [d.detect(text)["language"] for text in texts]
    parallel_results = [result["language"] for result in d.detect_many(texts, workers=3)]
    check("parallel = one by one", parallel_results, one_by_one)
    check("small batch", [r["language"] for r in d.detect_many([SAMPLES["odia"], ""])], ["odia", ""])
    check("tokens", d.tokens("नमस्ते, Ram! 123 ۔ test"), ["नमस्ते", "Ram", "test"])


if __name__ == "__main__":
    try:
        main()
    except Exception as error:                                # an unexpected crash counts as a failure
        import traceback
        traceback.print_exc()
        fails += 1
        print(f"FAIL unexpected error: {type(error).__name__}: {error}")
    print(f"FAILURES: {fails}")
    sys.exit(1 if fails else 0)
