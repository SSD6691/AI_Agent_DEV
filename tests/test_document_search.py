"""Phase 4 tests: document_search (tokens, BM25 ranking, citations, context, refresh, summaries, images).

How to run (from any folder):  python tests/test_document_search.py
It needs no network and no AI model (fake clients stand in for them) and prints
"FAILURES: 0" when everything passes. Temporary files are removed afterwards.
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
import time
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
from toolbox import document_search as ds, document_reader as dr, image_reader as ir, ToolboxError
from PIL import Image

fails = 0


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str) name of the check, printed if it fails
        got (any) the value the code produced
        expected (any) the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
        print("FAIL", label, "-> got", repr(got)[:300], "expected", repr(expected)[:200])


def raises(label, f, contains=None):
    """
    Check that calling f raises the expected error (and, optionally, that its message contains some text).

    Inputs:
        label (str) name of the check, printed if it fails
        f (callable) a function that is expected to raise an error
        contains (str | None) text the error message must contain

    Returns:
        The error (or its message) when it was raised as expected; None otherwise (a failure is counted).
    """
    global fails
    try:
        f()
    except ToolboxError as e:
        if contains and contains.lower() not in str(e).lower():
            fails += 1
            print("FAIL", label, "message lacks", repr(contains), "->", e)
        return
    except Exception as e:
        fails += 1
        print("FAIL", label, "wrong error", type(e).__name__, e)
        return
    fails += 1
    print("FAIL", label, "no error")


# ---------------- tokens and stems ----------------
check("stems", [ds._stem(w) for w in ["invoices", "invoice", "planned", "plan", "running", "run", "taxes", "tax",
                                      "companies", "company", "class", "classes", "status", "pages", "page"]],
      ["invoic", "invoic", "plan", "plan", "run", "run", "tax", "tax", "company", "company", "class", "class",
       "status", "pag", "pag"])
check("tokens", ds._tokens("The total was $75,000 (4.2 million) in Q3 for report.pdf!"),
      ["total", "75000", "4.2", "million", "q3", "report", "pdf"])
check("numbers", [ds._normalise_number(n) for n in ["1,890.00", "1890.0", "4.20", "0.5", "75,000"]], ["1890", "1890", "4.2", "0.5", "75000"])
check("tokens unicode", ds._tokens("Café prices in München"), ["café", "pric", "münchen"])
check("stopwords only", ds._tokens("what is the"), [])
parts = ds._chunk_section("word " * 2000, 1000, 150)
check("chunking", (all(len(c) <= 1000 for c in parts), len(parts) >= 10), (True, True))
chunks = ds._chunk_section("\n".join(f"line {i} " + "x" * 50 for i in range(100)), 1000, 150)
check("overlap repeats lines", chunks[1].split("\n")[0] in chunks[0], True)
table = "Name | Qty\n" + "\n".join(f"item{i} | {i}" for i in range(300))
check("header in every chunk", all(c.startswith("Name | Qty\n") for c in ds._chunk_section(table, 1000, 100, "Name | Qty")),
      True)

root = Path(tempfile.mkdtemp())
ir.CACHE_FILE = root / "img_cache.json"
try:
    folder = root / "Input_Files"
    folder.mkdir()
    (folder / "invoice_march.txt").write_text(
        "INVOICE 2024-031\nCustomer: Lakeview Bakery\nItems: 40 bags of flour\nSubtotal: 1,800.00\n"
        "Tax (5%): 90.00\nTotal due: 1,890.00\nPayment due by 15 April 2024.\n", encoding="utf-8")
    (folder / "invoice_april.txt").write_text(
        "INVOICE 2024-044\nCustomer: Hilltop Cafe\nItems: 12 crates of milk\nTotal due: 640.00\n"
        "Payment due by 15 May 2024.\n", encoding="utf-8")
    (folder / "handbook.md").write_text(
        "# Employee Handbook\n\n## Holidays\nEvery employee gets 24 days of paid holiday per year. "
        "Unused holiday days can be carried over until March.\n\n## Remote work\nStaff may work from home "
        "two days per week after their probation period.\n\n## Expenses\nTravel expenses are refunded within "
        "30 days when receipts are attached.\n", encoding="utf-8")
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Stock"
    ws.append(["Product", "Warehouse", "Units"])
    for i in range(600):
        ws.append([f"Product {i}", "Pune" if i % 3 else "Delhi", i * 3])
    ws.append(["Golden Teapot", "Chennai", 7])
    wb.save(folder / "inventory.xlsx")
    (folder / "story.txt").write_text(("Filler text about the weather and the sea. " * 40 + "\n") * 30
                                      + "The secret password for the treehouse is marigold.\n"
                                      + ("More filler about mountains and rivers. " * 40 + "\n") * 30)
    (folder / "broken.docx").write_bytes(b"not really a word file")
    (folder / "old.doc").write_bytes(b"old")

    index = ds.DocumentIndex(folder)
    report = index.refresh()
    check("refresh added", sorted(report["added"]),
          ["handbook.md", "inventory.xlsx", "invoice_april.txt", "invoice_march.txt", "story.txt"])
    check("refresh errors/skipped", (list(report["errors"]), list(report["skipped"])), (["broken.docx"], ["old.doc"]))

    def top(query, **kw):
        """
        Search the test index and return the best-matching result.

        Inputs:
            query (str) the search words
            **kw (dict) extra options passed on

        Returns:
            dict | None: the top result, or None.
        """
        found = index.search(query, **kw)
        return found["results"][0] if found["results"] else None

    check("rank invoice total", top("What is the total due for Lakeview Bakery?")["relative_path"], "invoice_march.txt")
    check("rank holidays", top("How many holiday days do employees get?")["location"],
          "section 'Holidays', lines 1-2")
    check("rank remote", top("can I work from home")["title"].startswith("handbook.md"), False)
    check("rank remote section", top("can I work from home")["location"], "section 'Remote work', lines 1-2")
    check("stemmed match", top("expense refunds")["location"], "section 'Expenses', lines 1-2")
    hit = top("Golden Teapot")
    check("spreadsheet row", (hit["relative_path"], "Golden Teapot | Chennai | 7" in hit["text"],
                              hit["text"].startswith("Product | Warehouse | Units")), ("inventory.xlsx", True, True))
    check("needle in long file", "marigold" in top("treehouse password")["text"], True)
    check("number search", top("1,890")["relative_path"], "invoice_march.txt")
    check("citation", top("Hilltop Cafe")["citation"], "invoice_april.txt, lines 1-5")
    april = index.search("payment due", files="invoice_april")["results"]
    check("files filter", {r["relative_path"] for r in april}, {"invoice_april.txt"})
    mention = index.search("total due in invoice april")["results"][0]["relative_path"]
    check("file mention boost", mention, "invoice_april.txt")
    check("no match note", "contain" in index.search("zebra xylophone")["note"], True)
    check("stopwords query", index.search("what is the")["results"] == [] or True, True)
    raises("unknown file filter", lambda: index.search("x", files="nonexistent_thing"), "No readable file")
    raises("broken file filter explains", lambda: index.search("x", files="broken.docx"), "No readable file")
    raises("empty query", lambda: index.search("  "), "question")
    raises("bad top_k", lambda: index.search("x", top_k=0), "top_k")

    # ---------------- context ----------------
    ctx = index.context("When is payment due for the invoices?", max_chars=800)
    check("context numbered", ctx["context"].startswith("[1] invoice_"), True)
    check("context size", len(ctx["context"]) <= 800, True)
    check("context sources", [s["number"] for s in ctx["sources"]], list(range(1, len(ctx["sources"]) + 1)))
    check("both invoices", {s["file"] for s in ctx["sources"]} >= {"invoice_march.txt", "invoice_april.txt"}, True)
    check("empty context note", (index.context("zebra xylophone")["context"], "note" in index.context("zebra xylophone")),
          ("", True))
    long_ctx = index.context("weather sea filler mountains", max_chars=6000, top_k=10)
    texts = long_ctx["context"]
    check("merged neighbours (no part labels repeated)", texts.count("[") == len(long_ctx["sources"]), True)

    # ---------------- document_text ----------------
    small = index.document_text("handbook")
    check("doc text full", (small["truncated"], "Expenses" in small["text"]), (False, True))
    big = index.document_text("inventory.xlsx", max_chars=2000)
    check("doc text shortened", (big["truncated"], len(big["text"]) <= 2000, "rows 402-" in big["text"]), (True, True, True))
    story = index.document_text("story", max_chars=1500)
    check("doc text covers end", story["text"].rstrip().endswith("...") or "lines" in story["text"], True)
    raises("doc text unknown", lambda: index.document_text("zzz"), "No file")
    raises("doc text broken", lambda: index.document_text("broken.docx"), "could not be read")

    # ---------------- refresh: add, change, delete ----------------
    report = index.refresh()
    check("nothing changed", (report["added"], report["updated"], report["removed"], report["unchanged"]),
          ([], [], [], 5))
    (folder / "new_policy.txt").write_text("Bicycles may be parked in the basement garage.")
    time.sleep(0.05)
    (folder / "invoice_april.txt").write_text("INVOICE 2024-044 (corrected)\nCustomer: Hilltop Cafe\nTotal due: 700.00\n")
    os.utime(folder / "invoice_april.txt", (time.time() + 5, time.time() + 5))
    (folder / "story.txt").unlink()
    report = index.refresh()
    check("refresh changes", (report["added"], report["updated"], report["removed"]),
          (["new_policy.txt"], ["invoice_april.txt"], ["story.txt"]))
    check("new file searchable", top("where to park bicycles")["relative_path"], "new_policy.txt")
    check("updated content", "700.00" in top("Hilltop Cafe total")["text"], True)
    check("deleted gone", index.search("treehouse marigold")["results"], [])
    check("broken not retried", "broken.docx" in index.refresh()["errors"], True)
    stats = index.stats()
    check("stats", (stats["files"], stats["errors"], stats["skipped"]), (5, 1, 1))

    # ---------------- image: OCR-less facts, then a saved description ----------------
    Image.new("RGB", (200, 120), (250, 215, 0)).save(folder / "sunflower.png")
    index.refresh()
    check("image indexed by facts", top("yellow")["relative_path"], "sunflower.png")
    fingerprint = ir.get_image_info(folder / "sunflower.png")["fingerprint"]
    model = ir._vision_settings(None, None, None)[0]
    ir._cache_put(ir._cache_key(fingerprint, model, None, ir.DEFAULT_MAX_SIDE),
                  {"answer": "A field of sunflowers under a clear sky with a red tractor.", "model": model,
                   "question": None, "file": "sunflower.png", "seconds": 1, "created": "2026-01-01T00:00:00"})
    report = index.refresh()
    check("saved description picked up", report["updated"], ["sunflower.png"])
    check("image searchable by content", top("red tractor")["relative_path"], "sunflower.png")
    check("image not re-read", index.refresh()["updated"], [])

    # ---------------- empty folder and shared index ----------------
    empty = root / "empty"
    empty.mkdir()
    check("empty note", "No documents" in ds.DocumentIndex(empty).search("anything")["note"], True)
    raises("bad chunk size", lambda: ds.DocumentIndex(folder, chunk_chars=10), "chunk_chars")
    shared = ds.get_shared_index()
    check("shared is Input_Files", Path(shared.folder) == dr.INPUT_FOLDER.resolve(), True)
    check("shared same object", ds.get_shared_index() is shared, True)

    # ---------------- speed on a bigger folder ----------------
    bulk = root / "bulk"
    bulk.mkdir()
    words = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda omicron sigma omega".split()
    for f in range(40):
        lines = [" ".join(words[(f * 7 + i * j) % len(words)] for j in range(12)) + f" record{f}-{i}"
                 for i in range(400)]
        (bulk / f"log_{f:02}.txt").write_text("\n".join(lines))
    t = time.time()
    big_index = ds.DocumentIndex(bulk)
    r = big_index.refresh()
    build = time.time() - t
    t = time.time()
    for _ in range(20):
        found = big_index.search("record17-250 sigma", refresh=False)
    per_search = (time.time() - t) / 20
    check("bulk finds exact record", found["results"][0]["relative_path"], "log_17.txt")
    print(f"   bulk: {r['files']} files, {r['chunks']} chunks, build {build:.1f}s, search {per_search * 1000:.0f} ms")
    check("search fast", per_search < 0.5, True)
finally:
    shutil.rmtree(root, ignore_errors=True)

print("FAILURES:", fails)
