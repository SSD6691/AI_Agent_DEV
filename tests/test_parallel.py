"""
tests/test_parallel.py

Tests for the parallel processing added across the project:
  - toolbox/parallel.py: results keep their order, one failure does not stop the others, context
    variables reach worker threads, PARALLEL_WORKERS=1 turns it off, map_processes really uses
    other processes and falls back to threads when it cannot
  - assistant_5: every request sees only its own state (use_state) even when several run at the
    same moment; the terminal state is untouched; events from worker threads are buffered and
    replayed in order; several tool calls of one round run at the same time (TOOL_PARALLEL=off
    runs them one by one); a whole answer with two tool calls shows its events in order
  - ai_provider: health checks run at the same time; a local server (Ollama) gets one request at
    a time while cloud providers are not limited
  - document_search: several changed files are read in parallel (threads and processes) with the
    same result as reading them one by one; a broken file is reported without stopping the others

How to run (from any folder):  python tests/test_parallel.py
It needs no network and no AI model and prints "FAILURES: 0" when everything passes.
(The checks live in main(): process pools start fresh Python processes that import this file,
and they must not run the tests again.)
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

import contextlib
import contextvars
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)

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


class Concurrency:
    """
    Measures how many pieces of work run at the same moment.

    Inputs (constructor):
        None.

    Output:
        An object with enter()/leave() and the attribute .peak (highest number seen at once).
    """

    def __init__(self):
        """
        Start counting from zero.

        Inputs:
            None.

        Returns:
            None.
        """
        self.lock, self.now, self.peak = threading.Lock(), 0, 0

    def enter(self):
        """
        One more piece of work started.

        Inputs:
            None.

        Returns:
            None.
        """
        with self.lock:
            self.now += 1
            self.peak = max(self.peak, self.now)

    def leave(self):
        """
        One piece of work finished.

        Inputs:
            None.

        Returns:
            None.
        """
        with self.lock:
            self.now -= 1


def main():
    """
    Run all checks.

    Inputs:
        None.

    Returns:
        int: Number of failures.
    """
    global fails
    temp = Path(tempfile.mkdtemp(prefix="assistant5_parallel_test_"))
    os.environ["DATABASE_URL"] = f"sqlite:///{(temp / 'p.db').as_posix()}"
    os.environ.pop("PARALLEL_WORKERS", None)
    os.environ.pop("TOOL_PARALLEL", None)
    with contextlib.redirect_stdout(io.StringIO()):
        import assistant_5 as a5
    from toolbox import ai_provider as ap, document_search, parallel, ToolboxError
    try:
        # ---------------- toolbox/parallel.py ----------------
        def slow_square(n):
            """
            Square a number slowly (to see overlap).

            Inputs:
                n (int): The number.

            Returns:
                int: n * n.

            Raises:
                ValueError: For n == 3 (to test error capture).
            """
            time.sleep(0.2)
            if n == 3:
                raise ValueError("three")
            return n * n

        started = time.time()
        results = parallel.map_threads(slow_square, [1, 2, 3, 4], workers=4)
        elapsed = time.time() - started
        check("order kept", [r[1] for r in results if r[0] == "ok"], [1, 4, 16])
        check("error captured", (results[2][0], str(results[2][1])), ("error", "three"))
        check("ran at the same time", elapsed < 0.6, True)
        check("empty input", parallel.map_threads(slow_square, []), [])
        marker = contextvars.ContextVar("marker", default="none")
        marker.set("visible")
        check("context reaches threads", [r[1] for r in parallel.map_threads(lambda _: marker.get(), [1, 2])],
              ["visible", "visible"])
        os.environ["PARALLEL_WORKERS"] = "1"
        check("PARALLEL_WORKERS=1", parallel.worker_count(10), 1)
        started = time.time()
        parallel.map_threads(slow_square, [1, 2, 4])
        check("one at a time when off", time.time() - started >= 0.55, True)
        os.environ["PARALLEL_WORKERS"] = "3"
        check("PARALLEL_WORKERS=3", parallel.worker_count(10), 3)
        check("never more than items", parallel.worker_count(2), 2)
        os.environ["PARALLEL_WORKERS"] = "oops"
        check("bad setting -> default", parallel.worker_count(100) >= 1, True)
        os.environ.pop("PARALLEL_WORKERS")

        pids = parallel.map_processes(parallel.worker_info, ["a", "b", "c"], workers=2)
        check("processes: all ok", [r[0] for r in pids], ["ok", "ok", "ok"])
        check("processes: items kept", [r[1][1] for r in pids], ["a", "b", "c"])
        check("processes: really other processes", all(r[1][0] != os.getpid() for r in pids), True)
        fallback = parallel.map_processes(lambda x: x * 2, [1, 2, 3], workers=2)    # lambdas cannot be pickled
        check("processes: fallback to threads", [r[1] for r in fallback], [2, 4, 6])

        # ---------------- assistant_5: per-request state ----------------
        terminal_role = a5.STATE.get("role")
        state_a, state_b = a5.new_state(web=True), a5.new_state(web=True)
        barrier = threading.Barrier(2)
        seen = {}

        def visitor(name, state):
            """
            Act as one web visitor: write and read the state while the other visitor does the same.

            Inputs:
                name (str): "a" or "b".
                state (dict): That visitor's state.

            Returns:
                None.
            """
            with a5.use_state(state):
                a5.STATE["role"] = f"role of {name}"
                barrier.wait(timeout=5)                  # both are inside use_state now
                time.sleep(0.05)
                seen[name] = a5.STATE["role"]

        threads = [threading.Thread(target=visitor, args=("a", state_a)),
                   threading.Thread(target=visitor, args=("b", state_b))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        check("visitor a sees own state", seen.get("a"), "role of a")
        check("visitor b sees own state", seen.get("b"), "role of b")
        check("states stored separately", (state_a["role"], state_b["role"]), ("role of a", "role of b"))
        check("terminal state untouched", a5.STATE.get("role"), terminal_role)
        with a5.use_state(state_a):
            check("use_state switches", a5.STATE["role"], "role of a")
        check("use_state restores", a5.STATE.get("role"), terminal_role)
        try:
            with a5.use_state(state_b):
                raise RuntimeError("boom")
        except RuntimeError:
            pass
        check("restored after an error", a5.STATE.get("role"), terminal_role)
        check("STATE works like a dict", ("web" in a5.STATE, len(a5.STATE) > 10, dict(a5.STATE)["web"]),
              (True, True, False))

        # ---------------- buffered events ----------------
        events = []
        with a5.use_state(a5.new_state(emit=events.append)):
            buffer = []
            token = a5._EVENT_BUFFER.set(buffer)
            a5.emit("notice", "buffered line", {"x": 1})
            a5._EVENT_BUFFER.reset(token)
            check("event buffered, not shown", (buffer, events), ([("notice", "buffered line", {"x": 1})], []))
            a5.emit("notice", "shown line")
            check("normal event shown", [e["text"] for e in events], ["shown line"])

        # ---------------- several tool calls at once ----------------
        real_run_tool = a5.run_tool
        meter = Concurrency()

        def fake_run_tool(name, arguments):
            """
            A slow tool that also emits a line (to check overlap and event order).

            Inputs:
                name (str): Tool name.
                arguments (str): JSON inputs.

            Returns:
                tuple: (args, result).
            """
            meter.enter()
            try:
                args = json.loads(arguments)
                a5.emit("notice", f"working on {args['n']}")
                time.sleep(0.3)
                return args, {"result": args["n"] * 10}
            finally:
                meter.leave()

        a5.run_tool = fake_run_tool
        try:
            calls = [NS(id=f"c{i}", function=NS(name="calculate", arguments=json.dumps({"n": i}))) for i in range(4)]
            started = time.time()
            finished = a5.run_tool_calls(calls)
            elapsed = time.time() - started
            check("tool results in order", [f[1]["result"] for f in finished], [0, 10, 20, 30])
            check("tool events kept per call", [f[3] for f in finished],
                  [[("notice", f"working on {i}", None)] for i in range(4)])
            check("tools ran at the same time", meter.peak > 1 and elapsed < 1.0, True)
            check("durations measured", all(f[2] >= 250 for f in finished), True)
            os.environ["TOOL_PARALLEL"] = "off"
            meter.peak = 0
            a5.run_tool_calls(calls[:2])
            check("TOOL_PARALLEL=off: one at a time", meter.peak, 1)
            os.environ.pop("TOOL_PARALLEL")

            # a full answer with two tool calls: the screen shows events in the original order
            shown = []

            class Client:
                """
                A fake AI: first asks for two tools, then answers.

                Inputs (constructor):
                    None.

                Output:
                    An object with chat.completions.create like an OpenAI client.
                """

                def __init__(self):
                    """
                    Prepare the two scripted replies.

                    Inputs:
                        None.

                    Returns:
                        None.
                    """
                    self.step = 0
                    self.chat = NS(completions=NS(create=self.create))

                def create(self, model=None, messages=None, **options):
                    """
                    Return the next scripted reply.

                    Inputs:
                        model (str): Ignored.
                        messages (list): The conversation.
                        **options: Ignored.

                    Returns:
                        object: Shaped like an OpenAI chat completion.
                    """
                    self.step += 1
                    if self.step == 1:
                        return NS(choices=[NS(message=NS(content="", tool_calls=[
                            NS(id="t1", function=NS(name="calculate", arguments='{"n": 1}')),
                            NS(id="t2", function=NS(name="calculate", arguments='{"n": 2}'))]))])
                    results = [m["content"] for m in messages if m.get("role") == "tool"]
                    return NS(choices=[NS(message=NS(content="done: " + " ".join(results), tool_calls=None))])

            state = a5.new_state(web=True, emit=shown.append)
            with a5.use_state(state):
                history = [{"role": "system", "content": ""}, {"role": "user", "content": "compute 6 * 7"}]
                reply = a5.get_ai_reply(Client(), "m", history, "a helpful assistant", "compute 6 * 7")
            kinds = [(e["kind"], e["text"].strip()[:14]) for e in shown]
            check("answer uses both results", reply, 'done: {"result": 10} {"result": 20}')
            check("events in original order", [k for k in kinds if k[0] in ("notice", "tool")][:4],
                  [("notice", "working on 1"), ("tool", kinds[1][1]), ("notice", "working on 2"),
                   ("tool", kinds[3][1])])
            check("tool results in history order", [m["tool_call_id"] for m in history if m.get("role") == "tool"],
                  ["t1", "t2"])
        finally:
            a5.run_tool = real_run_tool

        # ---------------- provider health checks and the local-server limit ----------------
        real_check = ap.check_provider

        def slow_check(provider):
            """
            A health check that takes 0.4 s (and fails for the provider named "broken").

            Inputs:
                provider (Provider): The provider.

            Returns:
                dict: A status.

            Raises:
                RuntimeError: For the "broken" provider.
            """
            time.sleep(0.4)
            if provider.model == "broken":
                raise RuntimeError("network down")
            return {"available": True, "reason": "ready"}

        def provider(name, model, meter_, local):
            """
            A provider whose client sleeps 0.2 s per request and measures overlap.

            Inputs:
                name (str): Provider name.
                model (str): Model name.
                meter_ (Concurrency): Overlap meter.
                local (bool): True = a local server URL.

            Returns:
                Provider: The provider.
            """
            def create(model, messages, **options):
                """
                Answer after 0.2 s, measuring how many requests overlap.

                Inputs:
                    model (str): Model.
                    messages (list): Messages.
                    **options: Ignored.

                Returns:
                    object: A chat completion.
                """
                meter_.enter()
                try:
                    time.sleep(0.2)
                    return NS(choices=[NS(message=NS(content="ok", tool_calls=None))],
                              usage=NS(prompt_tokens=1, completion_tokens=1, total_tokens=2))
                finally:
                    meter_.leave()

            url = "http://localhost:11434/v1" if local else "https://api.openai.com/v1"
            client = NS(chat=NS(completions=NS(create=create)), models=NS(list=lambda: NS(data=[])))
            return ap.Provider(name, url, "ollama" if local else "test-key-not-real", model, client=client)

        ap.check_provider = slow_check
        try:
            chain = ap.ProviderChain([provider("openai", "m1", Concurrency(), False),
                                      provider("ollama", "broken", Concurrency(), True),
                                      provider("ollama", "m3", Concurrency(), True)])
            started = time.time()
            statuses = chain.check_all()
            check("checks ran at the same time", time.time() - started < 1.0, True)
            check("check order kept", [s["available"] for s in statuses], [True, False, True])
            check("failed check reported", statuses[1]["reason"].startswith("check failed"), True)
        finally:
            ap.check_provider = real_check

        for local, expected_peak in ((True, 1), (False, 3)):
            meter = Concurrency()
            chain = ap.ProviderChain([provider("ollama" if local else "openai", "m", meter, local)])
            workers = [threading.Thread(target=lambda: chain.chat.completions.create(
                model="x", messages=[{"role": "user", "content": "hi"}])) for _ in range(3)]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()
            label = "local server: one request at a time" if local else "cloud: requests overlap"
            check(label, meter.peak, expected_peak)

        # ---------------- document index: several files read in parallel ----------------
        folder = temp / "files"
        folder.mkdir()
        for i in range(6):
            (folder / f"note_{i}.txt").write_text(f"Note number {i}. The secret word for file {i} is "
                                                  f"word{i}word.\n" * 20, encoding="utf-8")
        (folder / "broken.pdf").write_bytes(b"%PDF-1.4 this is not really a pdf")
        sequential_dir = temp / "files_seq"
        shutil.copytree(folder, sequential_dir)

        os.environ["PARALLEL_WORKERS"] = "1"
        report_seq = document_search.DocumentIndex(sequential_dir).refresh()
        os.environ.pop("PARALLEL_WORKERS")
        index = document_search.DocumentIndex(folder)
        report = index.refresh()
        check("threads: all files added", sorted(report["added"]), sorted(report_seq["added"]))
        check("threads: same chunks as one by one", report["chunks"], report_seq["chunks"])
        check("broken file reported", "broken.pdf" in report["errors"], True)
        check("search still works", "word4word" in index.search("word4word", top_k=1)["results"][0]["text"], True)

        real_threshold = document_search.PROCESS_MIN_BYTES
        used = {"processes": 0}
        real_map_processes = parallel.map_processes

        def counting_map_processes(function, items, workers=None):
            """
            Count calls to map_processes (to prove the process path is taken).

            Inputs:
                function (callable): The work.
                items (list): The inputs.
                workers (int | None): Most processes.

            Returns:
                list: map_processes results.
            """
            used["processes"] += 1
            return real_map_processes(function, items, workers)

        document_search.PROCESS_MIN_BYTES = 0
        parallel.map_processes = counting_map_processes
        try:
            folder2 = temp / "files_proc"
            shutil.copytree(folder, folder2)
            report2 = document_search.DocumentIndex(folder2).refresh()
            check("processes used for big batches", used["processes"], 1)
            check("processes: same files", sorted(report2["added"]), sorted(report_seq["added"]))
            check("processes: same chunks", report2["chunks"], report_seq["chunks"])
            check("processes: broken file reported", "broken.pdf" in report2["errors"], True)
        finally:
            document_search.PROCESS_MIN_BYTES = real_threshold
            parallel.map_processes = real_map_processes

        # ---------------- OCR of scanned pages and pictures (with a fake Tesseract) ----------------
        from PIL import Image
        from toolbox import document_reader, image_reader
        pages = []
        for number in range(1, 11):                     # 10 image-only pages = two batches of 8
            pages.append(Image.new("RGB", (300, 300), (number * 20, number * 20, number * 20)))
        scan_path = temp / "scan.pdf"
        pages[0].save(scan_path, save_all=True, append_images=pages[1:])
        ocr_meter = Concurrency()

        def page_of(picture):
            """
            Recover the page number from a test page's grey level.

            Inputs:
                picture (bytes | PIL.Image.Image): The page image.

            Returns:
                int: The page number (1-10).
            """
            image = picture if isinstance(picture, Image.Image) else Image.open(io.BytesIO(picture))
            return round(image.convert("L").getpixel((150, 150)) / 20)

        def fake_ocr(picture, language="eng"):
            """
            A slow fake OCR that "reads" the page number (page 5 cannot be read).

            Inputs:
                picture (bytes): The picture.
                language (str): Ignored.

            Returns:
                dict: {"text": str}

            Raises:
                ToolboxError: For page 5.
            """
            ocr_meter.enter()
            try:
                time.sleep(0.1)
                number = page_of(picture)
                if number == 5:
                    raise ToolboxError("unreadable")
                return {"text": f"text of page {number}"}
            finally:
                ocr_meter.leave()

        saved = (image_reader.PYTESSERACT_AVAILABLE, image_reader._find_tesseract,
                 image_reader.extract_text_from_image, image_reader.read_image)
        image_reader.PYTESSERACT_AVAILABLE = True
        image_reader._find_tesseract = lambda: "tesseract"
        image_reader.extract_text_from_image = fake_ocr
        try:
            document = document_reader.read_document("scan.pdf", folder=str(temp), pictures="ocr")
            titles = [s["title"] for s in document["sections"]]
            expected = [f"Page {n} (text read by OCR)" for n in range(1, 11) if n != 5]
            check("scanned pages in order", titles, expected)
            check("OCR text matches its page", [s["text"] for s in document["sections"]][:2],
                  ["text of page 1", "text of page 2"])
            check("unreadable page reported", any("no text layer" in w and "5" in w for w in document["warnings"]),
                  True)
            check("pages read by OCR at the same time", ocr_meter.peak > 1, True)

            picture_meter = Concurrency()

            def fake_read_image(data, levels=None, language="eng"):
                """
                A slow fake image analysis (picture 3 is a tiny icon and is skipped).

                Inputs:
                    data (bytes): The picture.
                    levels: Ignored.
                    language (str): Ignored.

                Returns:
                    dict: Like image_reader.read_image().
                """
                picture_meter.enter()
                try:
                    time.sleep(0.1)
                    number = page_of(data)
                    size = 10 if number == 3 else 300
                    return {"info": {"width": size, "height": size}, "summary": f"picture {number}",
                            "text": {"text": f"words in picture {number}"}}
                finally:
                    picture_meter.leave()

            image_reader.read_image = fake_read_image
            collector = document_reader._Collector()
            for number in range(1, 7):
                buffer = io.BytesIO()
                pages[number - 1].save(buffer, format="PNG")
                collector.image(f"slide {number}", buffer.getvalue())
            collector.image("slide 7", collector.pending_images[0][1])        # duplicate logo: analysed once
            document_reader._analyse_pictures(collector, "ocr", "eng")
            check("pictures in order, icon skipped, duplicate once",
                  [s["title"] for s in collector.sections],
                  [f"Picture (slide {n})" for n in (1, 2, 4, 5, 6)])
            check("picture text kept", collector.sections[0]["text"], "Text in the picture:\nwords in picture 1")
            check("pictures analysed at the same time", picture_meter.peak > 1, True)
        finally:
            (image_reader.PYTESSERACT_AVAILABLE, image_reader._find_tesseract,
             image_reader.extract_text_from_image, image_reader.read_image) = saved
    except Exception as error:                                # an unexpected crash counts as a failure
        import traceback
        traceback.print_exc()
        fails += 1
        print(f"FAIL unexpected error: {type(error).__name__}: {error}")
    finally:
        try:
            from toolbox import database
            for cached in list(database._engines.values()):
                cached.dispose()
            database.reset_engines()
        except Exception:
            pass
        shutil.rmtree(temp, ignore_errors=True)
    return fails


if __name__ == "__main__":
    count = main()
    print(f"FAILURES: {count}")
    sys.exit(1 if count else 0)
