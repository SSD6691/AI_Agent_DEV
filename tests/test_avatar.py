"""
tests/test_avatar.py

Tests for toolbox/avatar.py: every theme and expression draws valid SVG, roles pick the right
theme, colours and sizes are checked, user text can never be injected, PNG and data-URI
versions work, and agent events map to the right expressions.

How to run (from any folder):  python tests/test_avatar.py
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

import io
import sys

sys.path.insert(0, PROJECT_ROOT)
import defusedxml.ElementTree as SafeET
from PIL import Image
from toolbox import avatar as av, ToolboxError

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
        print("FAIL", label, "-> got", repr(got)[:300], "expected", repr(expected)[:200])


def raises(label, f, contains=None):
    """
    Check that calling f raises ToolboxError (and, optionally, that its message contains some text).

    Inputs:
        label (str): name of the check, printed if it fails
        f (callable): a function that is expected to raise an error
        contains (str | None): text the error message must contain

    Returns:
        None. Adds 1 to the global failure counter when no (or the wrong) error is raised.
    """
    global fails
    try:
        f()
    except ToolboxError as error:
        if contains and contains.lower() not in str(error).lower():
            fails += 1
            print("FAIL", label, "message lacks", repr(contains), "->", error)
        return
    except Exception as error:
        fails += 1
        print("FAIL", label, "wrong error", type(error).__name__, error)
        return
    fails += 1
    print("FAIL", label, "no error")


# ---------------- every theme x expression is valid SVG ----------------
themes = [t["key"] for t in av.list_themes()]
check("theme count", len(themes) >= 25, True)
bad = []
for key in themes:
    for expression in av.EXPRESSIONS:
        svg = av.make_avatar(theme=key, expression=expression)
        try:
            root = SafeET.fromstring(svg)
            if not root.tag.endswith("svg"):
                bad.append((key, expression, "not svg"))
        except Exception as error:
            bad.append((key, expression, str(error)[:80]))
check("all valid SVG", bad, [])
check("emoji and labels", all(t["emoji"] and t["label"] for t in av.list_themes()), True)

# ---------------- theme detection ----------------
cases = {
    "": "assistant", "a helpful assistant": "assistant", "a strict maths teacher": "teacher",
    "a pirate who teaches maths": "pirate", "senior software engineer": "programmer", "a tax lawyer": "lawyer",
    "a music teacher": "teacher", "a space pirate": "pirate", "help me with my taxes": "accountant",
    "You are Sherlock Holmes": "detective", "a friendly chef": "chef", "DOCTOR who explains simply": "doctor",
    "the Queen of England": "queen", "a gardener": "farmer", "a nasa scientist": "scientist",
    "a wise old wizard": "wizard", "a gym trainer": "coach", "a history storyteller": "writer",
    "Santa Claus": "santa", "a curious student": "student", "someone nice": "assistant",
}
for role, expected in cases.items():
    check(f"detect {role!r}", av.detect_theme(role), expected)
check("detect non-text", av.detect_theme(None), "assistant")

# ---------------- injection safety ----------------
evil = '<script>alert(1)</script> a pirate" onload="steal()" <img src=x onerror=y>'
svg = av.make_avatar(role=evil)
check("evil role picks theme", "Pirate avatar" in svg, True)
check("no injected text", any(bad in svg for bad in ("<script", "alert", "onload", "onerror", "steal", "<img")), False)
check("no javascript at all", "javascript" in svg.lower(), False)

# ---------------- colours, options, sizes ----------------
check("skin by name", av.SKIN_TONES["deep"] in av.make_avatar(theme="chef", skin="deep"), True)
check("hair by name", av.HAIR_COLOURS["pink"] in av.make_avatar(theme="chef", hair="pink"), True)
check("hex colours", "#123ABC" in av.make_avatar(theme="chef", skin="#123abc"), True)
check("outfit override", "#00FF88" in av.make_avatar(theme="lawyer", outfit="#00ff88"), True)
raises("bad skin", lambda: av.make_avatar(skin="green-ish"), "skin tone")
raises("bad hair", lambda: av.make_avatar(hair="url(javascript:x)"), "hair colour")
raises("bad outfit", lambda: av.make_avatar(outfit="red; background:url(x)"), "outfit")
raises("bad expression", lambda: av.make_avatar(expression="angry"), "expression")
raises("bad theme", lambda: av.make_avatar(theme="dragon"), "theme")
raises("bad size", lambda: av.make_avatar(size=5000), "size")
raises("bad animated", lambda: av.make_avatar(animated="yes"), "animated")
check("animated has style", "<style>" in av.make_avatar(), True)
check("still has no style", "<style>" in av.make_avatar(animated=False), False)
check("size attributes", 'width="96" height="96"' in av.make_avatar(size=96), True)
check("ids differ between avatars", av.make_avatar(theme="chef").split('id="bg')[1][:8] !=
      av.make_avatar(theme="pirate").split('id="bg')[1][:8], True)
check("robot ignores skin", av.SKIN_TONES["deep"] in av.make_avatar(theme="assistant", skin="deep"), False)

# ---------------- PNG and data URI ----------------
png = av.avatar_png(av.make_avatar(theme="wizard", expression="happy"), size=128)
image = Image.open(io.BytesIO(png))
check("png", (png[:8], image.size), (b"\x89PNG\r\n\x1a\n", (128, 128)))
check("png not blank", len(image.convert("RGB").getcolors(maxcolors=1_000_000) or []) > 20, True)
raises("png bad input", lambda: av.avatar_png("hello"), "SVG")
raises("png bad size", lambda: av.avatar_png(av.make_avatar(), size=10), "size")
uri = av.avatar_data_uri(av.make_avatar())
check("data uri", uri.startswith("data:image/svg+xml;base64,"), True)
raises("data uri bad input", lambda: av.avatar_data_uri(42), "SVG")

# ---------------- events -> expressions ----------------
for (kind, name), expected in {("tool", "calculate"): "calculating", ("tool", "math"): "calculating",
                               ("tool", "read_file"): "reading", ("files", None): "reading",
                               ("tool", "learned_count_vowels"): "learning", ("tool", "get_time"): "thinking",
                               ("error", None): "error", ("done", None): "happy", ("notice", None): "thinking"}.items():
    check(f"expression for {kind}/{name}", av.expression_for(kind, name), expected)
print("FAILURES:", fails)
