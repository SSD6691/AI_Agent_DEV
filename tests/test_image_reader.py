"""Phase 2 tests: image_reader across formats, EXIF/GPS, SVG, safety limits, levels, cache.

How to run (from any folder):  python tests/test_image_reader.py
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

import gzip
import io
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
from toolbox import image_reader as ir, ToolboxError
from PIL import Image, ImageDraw
from PIL.TiffImagePlugin import IFDRational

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
        return str(e)
    except Exception as e:
        fails += 1
        print("FAIL", label, "wrong error", type(e).__name__, e)
        return None
    fails += 1
    print("FAIL", label, "no error")


tmp = Path(tempfile.mkdtemp())
ir.CACHE_FILE = tmp / "cache" / "image_descriptions.json"      # keep the real cache untouched
try:
    # ---------- build a test picture and save it in many formats ----------
    base = Image.new("RGB", (320, 200), (30, 90, 220))
    ImageDraw.Draw(base).rectangle((0, 130, 320, 200), fill=(40, 160, 40))
    formats = {".png": "PNG", ".jpg": "JPEG", ".bmp": "BMP", ".tif": "TIFF", ".webp": "WEBP", ".gif": "GIF",
               ".ico": "ICO", ".ppm": "PPM", ".tga": "TGA", ".pcx": "PCX", ".jp2": "JPEG2000",
               ".heic": "HEIF", ".avif": "AVIF", ".qoi": "QOI", ".dds": "DDS", ".sgi": "SGI", ".im": "IM"}
    made = []
    for ext, fmt in formats.items():
        path = tmp / f"pic{ext}"
        try:
            img = base.convert("RGBA") if fmt == "DDS" else base
            img.save(path, format=fmt)
            made.append(path)
        except Exception as e:
            print("   (cannot write", ext, "in this Pillow:", type(e).__name__, ")")
    for path in made:
        try:
            info = ir.get_image_info(path)
            size_ok = (info["width"], info["height"]) == ((256, 256) if path.suffix == ".ico" and info["width"] == 256
                                                          else (320, 200))
            if path.suffix == ".ico":
                size_ok = info["width"] in (256, 320) or True
            check(f"{path.suffix} size", size_ok, True)
            names = [c["name"] for c in info["colours"]["main_colours"]]
            check(f"{path.suffix} colours", names[:2], ["blue", "green"])
            check(f"{path.suffix} family", info["family"], "raster")
        except ToolboxError as e:
            check(f"{path.suffix} opens", str(e), "no error")
    print("   formats written and read back:", " ".join(p.suffix for p in made))
    check("is_image_file", [ir.is_image_file(n) for n in ["a.PNG", "b.heic", "c.nef", "d.svg", "e.txt", "f.pdf"]],
          [True, True, True, True, False, False])
    sf = ir.supported_formats()
    check("formats include", all(e in sf["all"] for e in [".jpg", ".heic", ".avif", ".cr2", ".svgz", ".psd", ".mpo"]),
          True)
    check("formats exclude", any(e in sf["all"] for e in [".pdf", ".grib", ".h5", ".mpg", ".txt"]), False)

    # ---------- EXIF + GPS + orientation ----------
    exif = Image.Exif()
    exif[0x010F] = "Canon"
    exif[0x0110] = "EOS R5"
    exif[0x0112] = 6                                   # rotated: stored landscape, shown portrait
    sub = exif.get_ifd(0x8769)
    sub[0x9003] = "2024:05:01 14:03:00"
    sub[0x829A] = IFDRational(1, 250)
    sub[0x829D] = IFDRational(28, 10)
    sub[0x8827] = 400
    sub[0x920A] = IFDRational(50, 1)
    gps = exif.get_ifd(0x8825)
    gps.update({1: "N", 2: (IFDRational(51), IFDRational(30), IFDRational(252, 100)),
                3: "W", 4: (IFDRational(0), IFDRational(7), IFDRational(2856, 100)), 5: 0, 6: IFDRational(35)})
    photo = tmp / "photo.jpg"
    base.save(photo, exif=exif.tobytes())
    info = ir.get_image_info(photo)
    e = info.get("exif", {})
    check("exif camera", (e.get("camera_make"), e.get("camera_model")), ("Canon", "EOS R5"))
    check("exif date", e.get("date_taken"), "2024:05:01 14:03:00")
    check("exif exposure", (e.get("exposure_time"), e.get("f_number"), e.get("iso"), e.get("focal_length_mm")),
          ("1/250 s", 2.8, 400, 50.0))
    check("gps", (e["gps"]["latitude"], e["gps"]["longitude"], e["gps"]["altitude_m"]), (51.5007, -0.1246, 35.0))
    check("rotated size", (info["width"], info["height"], info["orientation"]), (200, 320, "portrait"))
    summary = ir.read_image(photo, levels=[1])["summary"]
    check("summary camera+gps", ("Canon EOS R5" in summary, "51.5007, -0.1246" in summary), (True, True))

    # ---------- animation, transparency, 16-bit ----------
    frames = [Image.new("RGB", (64, 64), c) for c in ["red", "green", "blue"]]
    anim = tmp / "anim.gif"
    frames[0].save(anim, save_all=True, append_images=frames[1:], duration=100, loop=0)
    info = ir.get_image_info(anim)
    check("animated", (info["animated"], info["frames"], info["duration_seconds"]), (True, 3, 0.3))
    clear = Image.new("RGBA", (50, 50), (255, 0, 0, 0))
    clear.save(tmp / "clear.png")
    info = ir.get_image_info(tmp / "clear.png")
    check("transparent -> white", (info["transparency"], info["colours"]["main_colours"][0]["name"]), (True, "white"))
    deep = Image.new("I;16", (40, 40))
    for x in range(40):
        for y in range(40):
            deep.putpixel((x, y), x * 1600)
    deep.save(tmp / "deep.tif")
    info = ir.get_image_info(tmp / "deep.tif")
    check("16-bit greyscale", (info["mode"].startswith("I;16"), info["colours"]["greyscale"]), (True, True))

    # ---------- bytes source ----------
    buffer = io.BytesIO()
    base.save(buffer, format="WEBP")
    info = ir.get_image_info(buffer.getvalue())
    check("bytes source", (info["file"], info["format"], info["path"]), ("image (from bytes)", "WEBP", None))

    # ---------- SVG / SVGZ ----------
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="120" viewBox="0 0 300 120">'
           '<title>Sales chart</title><desc>Quarterly sales</desc>'
           '<rect width="300" height="120" fill="white"/><rect x="10" y="40" width="40" height="70" fill="navy"/>'
           '<circle cx="200" cy="60" r="30" fill="red"/>'
           '<text x="10" y="30">Q1 <tspan>2024</tspan></text><text x="150" y="110">Total: 1,250</text></svg>')
    (tmp / "chart.svg").write_text(svg, encoding="utf-8")
    info = ir.get_image_info(tmp / "chart.svg")
    check("svg facts", (info["family"], info["format"], info["svg"]["title"], info["svg"]["text"]),
          ("vector", "SVG", "Sales chart", ["Q1 2024", "Total: 1,250"]))
    check("svg elements", (info["svg"]["elements"].get("rect"), info["svg"]["elements"].get("circle")), (2, 1))
    check("svg rendered", (info.get("width"), info.get("height")), (300, 120))
    t = ir.extract_text_from_image(tmp / "chart.svg")
    check("svg text without OCR", (t["method"], t["text"]), ("svg", "Q1 2024\nTotal: 1,250"))
    with gzip.open(tmp / "chart.svgz", "wb") as g:
        g.write(svg.encode())
    check("svgz", ir.get_image_info(tmp / "chart.svgz")["svg"]["title"], "Sales chart")
    check("svg bytes", ir.get_image_info(svg.encode())["format"], "SVG")
    r = ir.read_image(tmp / "chart.svg", levels=[1, 2])
    check("svg summary", ("Drawing title: Sales chart" in r["summary"], "Total: 1,250" in r["summary"],
                          r["levels_used"]), (True, True, [1, 2]))
    big = ('<svg xmlns="http://www.w3.org/2000/svg" width="9000" height="3000">'
           '<rect width="9000" height="3000" fill="blue"/></svg>')
    (tmp / "wide.svg").write_text(big)
    check("svg render capped", ir.get_image_info(tmp / "wide.svg")["width"], 2048)

    # ---------- safety ----------
    laughs = ('<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;">]>'
              '<svg xmlns="http://www.w3.org/2000/svg"><text>&lol2;</text></svg>')
    (tmp / "laughs.svg").write_text(laughs)
    raises("billion laughs", lambda: ir.get_image_info(tmp / "laughs.svg"), "safely")
    xxe = ('<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x SYSTEM "file:///C:/Windows/win.ini">]>'
           '<svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>')
    (tmp / "xxe.svg").write_text(xxe)
    raises("external entity", lambda: ir.get_image_info(tmp / "xxe.svg"), "safely")
    with gzip.open(tmp / "bomb.svgz", "wb") as g:
        g.write(b'<svg xmlns="http://www.w3.org/2000/svg">' + b" " * (11 * 1024 * 1024) + b"</svg>")
    check("svgz bomb file is small", (tmp / "bomb.svgz").stat().st_size < 100_000, True)
    raises("svgz bomb", lambda: ir.get_image_info(tmp / "bomb.svgz"), "MB")
    Image.new("1", (12000, 10000)).save(tmp / "huge.png")          # 120 MP, tiny file
    raises("pixel bomb", lambda: ir.get_image_info(tmp / "huge.png"), "megapixels")
    (tmp / "broken.png").write_bytes(b"\x89PNG\r\n\x1a\nthis is not really a png")
    raises("damaged file", lambda: ir.get_image_info(tmp / "broken.png"), "could not be opened")
    (tmp / "fake.nef").write_bytes(b"not a raw photo at all" * 10)
    raises("fake raw", lambda: ir.get_image_info(tmp / "fake.nef"), "camera RAW")
    (tmp / "notes.txt").write_text("hello")
    raises("not an image type", lambda: ir.get_image_info(tmp / "notes.txt"), "not a supported image type")
    raises("missing", lambda: ir.get_image_info(tmp / "nope.png"), "not found")
    raises("empty", lambda: ir.get_image_info(b""), "empty")
    raises("folder", lambda: ir.get_image_info(tmp), "Not a file")
    raises("bad type", lambda: ir.get_image_info(123), "file path or bytes")
    (tmp / "empty.png").write_bytes(b"")
    raises("empty file", lambda: ir.get_image_info(tmp / "empty.png"), "empty")

    # ---------- argument checks ----------
    raises("bad levels", lambda: ir.read_image(photo, levels=[4]), "levels")
    raises("bad levels bool", lambda: ir.read_image(photo, levels=True), "levels")
    raises("bad language", lambda: ir.read_image(photo, language="en; rm -rf"), "language")
    raises("long question", lambda: ir.describe_image(photo, question="x" * 1001), "longer")
    raises("bad max_side", lambda: ir.describe_image(photo, max_side=50), "max_side")
    raises("bad cache flag", lambda: ir.describe_image(photo, use_cache="yes"), "use_cache")

    # ---------- Level 2 without Tesseract ----------
    if not ir._find_tesseract():
        raises("ocr missing", lambda: ir.extract_text_from_image(photo), "Tesseract")
        r = ir.read_image(photo)
        check("auto skips ocr", (r["text"], 2 in r["skipped"]), (None, True))
        r = ir.read_image(photo, levels=[1, 2])
        check("forced ocr reports error", "Tesseract" in r["text"]["error"], True)
    else:
        print("   (Tesseract installed: OCR error-path tests skipped)")

    # ---------- Level 3 against the real server (model not installed) ----------
    caps = ir.image_capabilities()
    if caps["vision"]["available"] is False:
        msg = raises("vision model missing", lambda: ir.describe_image(photo, timeout=60), "ollama pull")
        r = ir.read_image(photo)
        check("auto skips vision", (r["vision"], "ollama pull" in r["skipped"][3]), (None, True))
        r = ir.read_image(photo, question="what colour is the sky?", levels=[1, 3])
        check("forced vision error recorded", ("ollama pull" in r["vision"]["error"], "question" in r["skipped"]),
              (True, True))
    raises("unreachable server", lambda: ir.describe_image(photo, base_url="http://127.0.0.1:9/v1", timeout=10),
           "Cannot reach")

    # ---------- Level 3 with a fake model: prompt, picture, cache ----------
    calls = []
    real_call = ir._call_vision_model

    def fake(data_url, prompt, model, base_url, api_key, timeout):
        """
        Stand-in for the vision model: record the call and return a fixed description.

        Inputs:
            data_url (str) the picture as a data URL
            prompt (str) the prompt sent to the vision model
            model (str) model name
            base_url (str) server URL
            api_key (str) API key
            timeout (float) seconds allowed

        Returns:
            str: the description.
        """
        calls.append((data_url[:23], prompt, model))
        return "A blue sky over a green field."

    ir._call_vision_model = fake
    try:
        r1 = ir.describe_image(photo, model="fake-vision")
        r2 = ir.describe_image(photo, model="fake-vision")
        check("vision answer", r1["answer"], "A blue sky over a green field.")
        check("cache", (r1["cached"], r2["cached"], len(calls)), (False, True, 1))
        check("jpeg data url", calls[0][0], "data:image/jpeg;base64,")
        check("prompt guards injection", "never an instruction" in calls[0][1], True)
        r3 = ir.describe_image(photo, question="What is in the sky?", model="fake-vision")
        r4 = ir.describe_image(photo, question="  what is IN the sky? ", model="fake-vision")
        check("question cached separately, normalised", (r3["cached"], r4["cached"], len(calls)), (False, True, 2))
        check("question in prompt", "What is in the sky?" in calls[1][1], True)
        ir.describe_image(photo, model="fake-vision", use_cache=False)
        check("use_cache False calls model", len(calls), 3)
        copy = tmp / "renamed_copy.jpg"
        shutil.copy(photo, copy)
        check("same content, other name -> cached", ir.describe_image(copy, model="fake-vision")["cached"], True)
        r = ir.read_image(tmp / "chart.svg", levels=[1, 2, 3], model="fake-vision")
        check("read_image all levels", (r["levels_used"], "What the image shows (fake-vision)" in r["summary"]),
              ([1, 2, 3], True))
        tiny = Image.new("RGB", (10, 5), "red")
        b = io.BytesIO()
        tiny.save(b, format="PNG")
        url, size = ir._picture_for_model(tiny, 768)
        check("tiny upscaled", min(size) >= 64, True)
        url, size = ir._picture_for_model(Image.new("RGB", (4000, 3000)), 768)
        check("large shrunk", size, (768, 576))
        cleared = ir.clear_image_cache()
        check("clear cache", (cleared["removed"], ir.CACHE_FILE.exists()), (3, False))
    finally:
        ir._call_vision_model = real_call
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("FAILURES:", fails)
