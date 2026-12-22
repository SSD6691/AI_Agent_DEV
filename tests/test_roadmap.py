"""
tests/test_roadmap.py

Tests for the study roadmap (toolbox/subjects and toolbox/subjects/roadmap) and its command and chat tool:
  - subject and stage names and aliases ("CS", "maths", "class 11", "uni", "grad", "advanced" -> master's)
  - the data: four subjects x six stages in order, every stage with topic groups and (except PhD) a checkpoint,
    known topics from the roadmap in the right places, resources from the roadmap and from the web (marked, with
    a note), the cross-subject parts (overview, prerequisites, AI-agent shortcut, research advice)
  - the shared operation registry: every maths operation is subject "math", levels map onto stages, the
    calculators of a stage are counted (maths and physics), a wrong subject is refused
  - link checking with a stand-in network (ok, blocks robots, broken, an error in one check)
  - ROADMAP.md matches the data and holds no personal details
  - /roadmap (overview, subject, stage in either order, order, agents, research, usage), the study_roadmap chat
    tool, its tool line and the words that select it; the web chat keeps the slow link check for admins

Everything runs offline.

How to run (from any folder):  python tests/test_roadmap.py
It prints "FAILURES: 0" when everything passes.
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
import shutil
import sys
import tempfile
from pathlib import Path

TEMP = tempfile.mkdtemp(prefix="assistant5_roadmap_test_")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(TEMP) / 'roadmap.db').as_posix()}")
os.environ["AI_WELCOME"] = "off"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import assistant_5 as a5
from toolbox import ToolboxError
from toolbox import subjects
from toolbox.maths import _core
from toolbox.subjects import roadmap
from toolbox.subjects.roadmap import common

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):       What is checked.
        got (object):      The actual value.
        expected (object): The expected value.

    Returns:
        None.
    """
    global fails
    if got == expected:
        print(f"ok   {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def raises(label, function, *args, errors=(ToolboxError,), **kwargs):
    """
    Check that a call raises one of the given errors.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.
        errors (tuple):      The accepted error types.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except errors:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "/".join(e.__name__ for e in errors))
        return
    check(label, "no error", "/".join(e.__name__ for e in errors))


try:
    # ---------------- names and aliases ----------------
    check("subjects", [subjects.subject_key(x) for x in ("Physics", "maths", "CS", "computer science", "chem", "art")],
          ["physics", "math", "cs", "cs", "chemistry", None])
    check("stages", [subjects.stage_key(x) for x in ("primary", "class 7", "Class 11", "uni", "grad", "advanced", "PhD",
                                                     "class 15", "kindergarten")],
          ["primary", "middle", "high", "university", "masters", "masters", "phd", None, None])
    raises("unknown subject", subjects.require_subject, "art")
    raises("unknown stage", subjects.require_stage, "kindergarten")

    # ---------------- the data ----------------
    check("no data problems", roadmap.validate(), [])
    check("four subjects", [s["key"] for s in roadmap.subjects()], ["math", "physics", "chemistry", "cs"])
    check("six stages each", {s["key"]: [x["stage"] for x in s["stages"]] for s in roadmap.subjects()},
          {k: list(subjects.STAGES) for k in subjects.SUBJECTS})
    rows = roadmap.summary()
    check("lots of topics", sum(r["topics"] for r in rows) > 1400, True)
    check("every stage has groups", [f"{r['subject']}/{r['stage']}" for r in rows if not r["groups"]], [])
    groups = {g["name"]: g["topics"] for g in roadmap.stage_view("physics", "high")["groups"]}
    check("physics high mechanics", "projectiles" in groups["Mechanics"], True)
    check("chemistry high equilibrium", "Le Chatelier's principle" in
          {t for g in roadmap.stage_view("chemistry", "high")["groups"] for t in g["topics"]}, True)
    check("cs university checkpoint", "NP-complete" in roadmap.stage_view("cs", "university")["checkpoint"], True)
    check("math university table", [r["topic"] for r in roadmap.stage_view("math", "university")["table"]][:3],
          ["Calculus", "Proofs", "Linear algebra"])
    check("phd has no checkpoint but groups", (roadmap.stage_view("math", "phd")["checkpoint"],
                                               len(roadmap.stage_view("math", "phd")["groups"]) > 10), ("", True))
    web = [item for s in roadmap.subjects() for st in s["stages"] for item in st["resources"] if item["source"] == "web"]
    check("web resources added, each with a note", (len(web) >= 40, all(item["note"] for item in web)), (True, True))
    check("every stage of stages 1-4 has a resource", [f"{r['subject']}/{r['stage']}" for r in rows
                                                       if r["resources"] == 0 and r["stage"] in subjects.STAGES[:4]], [])
    check("prerequisites", len(common.DEPENDENCIES), 7)
    check("AI-agent shortcut", (len(common.AGENT_SHORTCUT), common.AGENT_SHORTCUT[4]["resources"][0]["url"]),
          (6, "https://www.anthropic.com/engineering/building-effective-agents"))
    check("research advice", len(common.RESEARCH_ADVICE), 6)
    links = roadmap.all_links()
    check("links deduplicated", len({row["url"] for row in links}) == len(links), True)
    check("link use recorded", "math/primary" in next(r for r in links if r["url"] == "https://www.khanacademy.org/math")["used_in"],
          True)

    # ---------------- the registry ----------------
    check("maths operations are subject math", {e.get("subject") for e in _core.REGISTRY.values()
                                                if e["function"].__module__.startswith("toolbox.maths")}, {"math"})
    for package, subject_name in (("toolbox.physics", "physics"), ("toolbox.chemistry", "chemistry"),
                                  ("toolbox.compsci", "cs")):
        check(f"{subject_name} operations are subject {subject_name}",
              {e.get("subject") for e in _core.REGISTRY.values() if e["function"].__module__.startswith(package)}
              <= {subject_name}, True)
    check("level mapping", (subjects.LEVEL_TO_STAGE["advanced"], subjects.LEVEL_TO_STAGE["ml"]), ("masters", "masters"))
    check("calculators counted", len(roadmap.calculators("math", "high")) > 50, True)
    physics_high = roadmap.calculators("physics", "high")
    check("physics calculators counted", len(physics_high) > 50, True)
    check("physics calculators carry roadmap group names", "Mechanics" in {c["topic"] for c in physics_high}, True)
    check("chemistry calculators counted", len(roadmap.calculators("chemistry", "high")) > 30, True)
    cs_high = roadmap.calculators("cs", "high")
    check("computer-science calculators counted", len(cs_high) > 25, True)
    check("computer-science calculators carry roadmap group names", "Data representation" in {c["topic"] for c in cs_high},
          True)
    check("PhD computer-science calculators counted", len(roadmap.calculators("cs", "phd")) >= 15, True)
    try:
        _core.register(lambda: 1, "high", "x", subject="biology")
        check("unknown subject refused", "accepted", "refused")
    except RuntimeError:
        check("unknown subject refused", "refused", "refused")

    # ---------------- link checking (stand-in network) ----------------
    sample = [{"url": u, "names": [u], "source": "roadmap", "used_in": []}
              for u in ("https://ok.example", "https://robots.example", "https://down.example", "https://crash.example")]

    def fake(url):
        """Answer like a website would. Inputs: url. Returns: status. Raises: for the crash site."""
        if "crash" in url:
            raise ValueError("boom")
        return {"https://ok.example": 200, "https://robots.example": 403, "https://down.example": "URLError"}[url]

    states = {r["url"]: r["state"] for r in roadmap.check_links(fetch=fake, links=sample)}
    check("link states", list(states.values()), ["ok", "blocks robots", "broken", "broken"])

    # ---------------- ROADMAP.md ----------------
    document = (Path(PROJECT_ROOT) / "ROADMAP.md").read_text(encoding="utf-8")
    check("ROADMAP.md matches the data", document == roadmap.roadmap_markdown(), True)
    check("no personal details in ROADMAP.md", any(word in document.lower() for word in ("iit friends", "shounak", "@gmail")),
          False)

    # ---------------- command and chat tool ----------------
    check("/roadmap", "Primary school" in a5.handle_command("/roadmap"), True)
    check("/roadmap subject", "One stage: /roadmap chemistry high" in a5.handle_command("/roadmap chemistry"), True)
    check("/roadmap stage", "Kirchhoff" in a5.handle_command("/roadmap physics class 11"), True)
    check("/roadmap either order", "epsilon-delta" in a5.handle_command("/roadmap uni math"), True)
    check("/roadmap two-word subject", "SQL" in a5.handle_command("/roadmap computer science high"), True)
    check("/roadmap order", "linear algebra and differential equations" in a5.handle_command("/roadmap order"), True)
    check("/roadmap agents", "modelcontextprotocol.io" in a5.handle_command("/roadmap agents"), True)
    check("/roadmap research", "three passes" in a5.handle_command("/roadmap research"), True)
    raises("/roadmap usage", a5.handle_command, "/roadmap biology", errors=(a5.CommandError,))
    _, result = a5.run_tool("study_roadmap", {"subject": "chemistry", "stage": "university"})
    check("tool stage", ("Clayden" in result["text"], result["title"]), (True, "chemistry university"))
    check("tool overview", a5.run_tool("study_roadmap", {})[1]["title"], "overview")
    check("tool line", a5.describe_tool_use("study_roadmap", {}, {"title": "physics high"}),
          "   [🎓 study: study_roadmap → physics high]")
    check("study words select the tool", [bool(a5.TOOL_GROUP_PATTERNS["study"].search(q)) for q in
                                          ("Which book should I use for quantum mechanics?", "what should I learn after calculus",
                                           "what is 2 + 2")], [True, True, False])
    from streamlit.testing.v1 import AppTest
    from toolbox import auth, database
    chat = AppTest.from_file(APP_FILE, default_timeout=120)
    chat.session_state["user"] = auth.public_user(database.create_user("roadmap@example.com", is_verified=True))
    chat.run()
    chat.chat_input[0].set_value("/roadmap links").run()
    check("link check is for admins on the web", "admin" in chat.session_state["messages"][-1]["content"], True)
    chat.chat_input[0].set_value("/roadmap physics high").run()
    check("/roadmap in the web chat", "Bernoulli" in chat.session_state["messages"][-1]["content"], True)
    check("chat has no errors", [e.value for e in chat.exception], [])
    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
except Exception as error:                            # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    shutil.rmtree(TEMP, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
