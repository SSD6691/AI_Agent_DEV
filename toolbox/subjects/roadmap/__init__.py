"""
toolbox/subjects/roadmap/__init__.py

The study roadmap for mathematics, physics, chemistry and computer science, from primary school to PhD: topic
groups, resources, checkpoints and prerequisites - and how much of each stage the assistant can already
calculate (operations in the shared registry of toolbox/maths/_core.py).

How it works:
    - Each subject's data is in its own module (math.py, physics.py, chemistry.py, cs.py); the shared parts are
      in common.py. The modules are loaded once, in parallel threads, and checked by validate().
    - Resources come from the original roadmap ("roadmap") or were added from the open internet ("web").
    - check_links() checks every link at the same time (threads); a site that refuses robots (HTTP 401/403/429)
      counts as "blocks automated checks", not as broken. Windows Python sometimes lacks a certificate a site
      needs, so a failed secure connection is retried once without certificate checking - only to see that the
      page exists; nothing is sent.
    - roadmap_markdown() writes ROADMAP.md from the same data, so the document cannot drift.

What this file provides:
    subjects() / subject(key)            - every subject, or one, with its six stages.
    stage_view(subject, stage)           - one stage with its groups, resources, checkpoint and calculators.
    calculators(subject, stage)          - the registered operations for a subject at a stage.
    summary()                            - counts per subject and stage.
    all_links()                          - every link (deduplicated) with where it is used.
    check_links(fetch, workers)          - check every link (parallel threads).
    format_overview() / format_stage(..) / format_dependencies() / format_agents() / format_research()
                                         - terminal text.
    validate()                           - problems in the data (tests).
    roadmap_markdown() / write_roadmap_markdown(path) - ROADMAP.md.
"""

import functools
import importlib
import os
import ssl
import urllib.request
from pathlib import Path

from toolbox import parallel
from toolbox.errors import ToolboxError
from toolbox.subjects import LEVEL_TO_STAGE, STAGE_NAMES, STAGES, SUBJECTS, require_stage, require_subject
from toolbox.subjects.roadmap import common

USER_AGENT = "assistant5-roadmap-link-check/1.0"
BLOCKS_ROBOTS = {401, 403, 429}


@functools.lru_cache(maxsize=1)
def _load():
    """
    Load the four subject modules (in parallel threads, once).

    Inputs:
        None.

    Returns:
        dict: subject key -> list of stage dicts (or {"error": text} when a module failed).
    """
    keys = list(SUBJECTS)
    results = parallel.map_threads(lambda key: importlib.import_module(f"toolbox.subjects.roadmap.{key}").STAGES, keys)
    return {key: (value if status == "ok" else {"error": f"{type(value).__name__}: {value}"})
            for key, (status, value) in zip(keys, results)}


def subject(key):
    """
    One subject with its six stages.

    Inputs:
        key (str): A subject key or name ("physics", "CS", "maths").

    Returns:
        dict: {"key", "name", "icon", "intro", "stages": [stage dicts in order]}.

    Raises:
        ToolboxError: For unknown subjects or a module that failed to load.
    """
    key = require_subject(key)
    data = _load()[key]
    if isinstance(data, dict):
        raise ToolboxError(f"The {key} roadmap could not be loaded: {data['error']}")
    return {"key": key, **SUBJECTS[key], "stages": data}


def subjects():
    """
    Every subject.

    Inputs:
        None.

    Returns:
        list[dict]: subject() results in the order math, physics, chemistry, cs.
    """
    return [subject(key) for key in SUBJECTS]


@functools.lru_cache(maxsize=1)
def _registry():
    """
    The shared operation registry (maths, and the other subjects once they are built).

    Inputs:
        None.

    Returns:
        dict: name -> registry entry ({} when the maths library cannot be imported).
    """
    try:
        import toolbox.maths  # noqa: F401  (importing registers every operation)
        for name in ("physics", "chemistry", "compsci"):
            try:
                importlib.import_module(f"toolbox.{name}")
            except ImportError:                        # that subject's calculators are not built yet
                pass
        from toolbox.maths._core import REGISTRY
        return REGISTRY
    except Exception:                                  # the roadmap still works without calculators
        return {}


def calculators(subject_key, stage):
    """
    The operations registered for a subject at a stage (maths levels are mapped: "advanced" -> master's).

    Inputs:
        subject_key (str): A subject key or name.
        stage (str):       A stage key or alias.

    Returns:
        list[dict]: {"name", "topic", "summary"} sorted by topic.
    """
    key, stage = require_subject(subject_key), require_stage(stage)
    rows = [{"name": name, "topic": entry["topic"], "summary": entry["summary"]}
            for name, entry in _registry().items()
            if entry.get("subject", "math") == key and LEVEL_TO_STAGE.get(entry["level"]) == stage]
    return sorted(rows, key=lambda r: (r["topic"], r["name"]))


def stage_view(subject_key, stage):
    """
    One stage of one subject, with everything a page or command shows.

    Inputs:
        subject_key (str): A subject key or name.
        stage (str):       A stage key or alias ("uni", "class 11").

    Returns:
        dict: The stage dict plus "subject", "subject_name", "icon", "stage_name", "overview" (one line),
              "calculators" (list) and "position" (1-6).
    """
    data = subject(subject_key)
    stage = require_stage(stage)
    found = next(s for s in data["stages"] if s["stage"] == stage)
    return {**found, "subject": data["key"], "subject_name": data["name"], "icon": data["icon"],
            "stage_name": STAGE_NAMES[stage], "overview": common.OVERVIEW[stage][data["key"]],
            "calculators": calculators(data["key"], stage), "position": STAGES.index(stage) + 1}


def _stage_links(stage):
    """
    Every link of one stage (resources and table rows).

    Inputs:
        stage (dict): A stage dict.

    Returns:
        list[dict]: link() / web() dicts.
    """
    return list(stage["resources"]) + [item for r in stage["table"] for item in r["free"]]


def all_links():
    """
    Every link in the roadmap, once each, with the places it is used.

    Inputs:
        None.

    Returns:
        list[dict]: {"url", "names": [..], "source": "roadmap" | "web", "used_in": ["math/high", ...]}.
    """
    found = {}

    def add(item, place):
        """Record one link. Inputs: link dict, place text. Returns: None."""
        if not item.get("url"):
            return
        entry = found.setdefault(item["url"], {"url": item["url"], "names": [], "source": item["source"], "used_in": []})
        if item["name"] not in entry["names"]:
            entry["names"].append(item["name"])
        if place not in entry["used_in"]:
            entry["used_in"].append(place)
        if item["source"] == "roadmap":
            entry["source"] = "roadmap"

    for data in subjects():
        for stage in data["stages"]:
            for item in _stage_links(stage):
                add(item, f"{data['key']}/{stage['stage']}")
    for item in common.COMPLETENESS_LINKS:
        add(item, "about")
    for step in common.AGENT_SHORTCUT:
        for item in step["resources"]:
            add(item, "agents")
    return sorted(found.values(), key=lambda e: e["url"])


def _fetch_status(url, timeout=20):
    """
    The HTTP status of a page (HEAD, then GET; one retry without certificate checks when the secure
    connection itself fails - only to see that the page exists).

    Inputs:
        url (str):     The address.
        timeout (int): Seconds per attempt.

    Returns:
        int | str: The HTTP status, or an error name ("URLError", "timeout").
    """
    last = "?"
    for context in (None, ssl._create_unverified_context()):
        for method in ("HEAD", "GET"):
            try:
                request = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
                    return response.status
            except urllib.error.HTTPError as error:
                last = error.code
                if method == "GET":
                    return error.code
            except Exception as error:                 # connection problems: try the next way
                last = type(error).__name__
        if isinstance(last, int):
            return last
    return last


def check_links(fetch=None, workers=16, links=None):
    """
    Check every link at the same time (threads - each check waits on the network).

    Inputs:
        fetch (callable | None): fetch(url) -> status (tests pass a stand-in; None = _fetch_status).
        workers (int):           Checks at once.
        links (list | None):     all_links() results to check (None = all).

    Returns:
        list[dict]: all_links() rows plus "status" and "state": "ok" | "blocks robots" | "broken".
    """
    rows = links if links is not None else all_links()
    fetch = fetch or _fetch_status
    results = parallel.map_threads(lambda entry: fetch(entry["url"]), rows, workers=workers)
    out = []
    for entry, (status, value) in zip(rows, results):
        code = value if status == "ok" else type(value).__name__
        state = "ok" if isinstance(code, int) and 200 <= code < 400 else \
            "blocks robots" if code in BLOCKS_ROBOTS else "broken"
        out.append({**entry, "status": code, "state": state})
    return out


def summary():
    """
    Counts per subject and stage.

    Inputs:
        None.

    Returns:
        list[dict]: {"subject", "stage", "groups", "topics", "resources", "web", "calculators"} per pair.
    """
    rows = []
    for data in subjects():
        for stage in data["stages"]:
            links = _stage_links(stage)
            rows.append({"subject": data["key"], "stage": stage["stage"], "groups": len(stage["groups"]),
                         "topics": sum(len(g["topics"]) for g in stage["groups"]), "resources": len(links),
                         "web": sum(1 for item in links if item["source"] == "web"),
                         "calculators": len(calculators(data["key"], stage["stage"]))})
    return rows


def validate():
    """
    Problems in the roadmap data (used by the tests).

    Inputs:
        None.

    Returns:
        list[str]: Problems (empty = good).
    """
    problems = [f"{key}: {data['error']}" for key, data in _load().items() if isinstance(data, dict)]
    for key, data in _load().items():
        if isinstance(data, dict):
            continue
        if [s["stage"] for s in data] != list(STAGES):
            problems.append(f"{key}: the stages must be {', '.join(STAGES)} in that order")
        for stage in data:
            where = f"{key}/{stage['stage']}"
            if not stage["groups"]:
                problems.append(f"{where}: no topic groups")
            if stage["stage"] != "phd" and not stage["checkpoint"]:
                problems.append(f"{where}: no checkpoint")
            for group in stage["groups"]:
                if not group["topics"]:
                    problems.append(f"{where}: group {group['name']!r} has no topics")
            for item in _stage_links(stage):
                if item["url"] and not item["url"].startswith(("http://", "https://")):
                    problems.append(f"{where}: bad link {item['url']}")
                if item["source"] == "web" and not item["note"]:
                    problems.append(f"{where}: web resource {item['name']!r} needs a note")
    return problems


# ---------------------------------------------------------------------------
# Terminal text
# ---------------------------------------------------------------------------
def format_overview():
    """
    The overview table (every subject, every stage) as text.

    Inputs:
        None.

    Returns:
        str: The text.
    """
    lines = ["📚 Study roadmap: math, physics, chemistry and computer science", "", common.HOW_TO_USE, ""]
    for stage in STAGES:
        lines.append(f"{STAGES.index(stage) + 1}. {STAGE_NAMES[stage]}")
        for key, data in SUBJECTS.items():
            lines.append(f"   {data['icon']} {data['name']:<17} {common.OVERVIEW[stage][key]}")
    lines += ["", "Details: /roadmap physics high   Prerequisites: /roadmap order   "
                  "AI agents: /roadmap agents   Research: /roadmap research"]
    return "\n".join(lines)


def _format_link(item):
    """
    One resource as a text line.

    Inputs:
        item (dict): A link() / web() dict.

    Returns:
        str: "Name - url (added from the web: note)".
    """
    text = item["name"] + (f" - {item['url']}" if item["url"] else "")
    return text + (f"  [added from the web: {item['note']}]" if item["source"] == "web" else "")


def format_stage(subject_key, stage):
    """
    One stage of one subject as text.

    Inputs:
        subject_key (str): A subject key or name.
        stage (str):       A stage key or alias.

    Returns:
        str: The text.
    """
    view = stage_view(subject_key, stage)
    lines = [f"{view['icon']} {view['subject_name']} · stage {view['position']}: {view['stage_name']} - {view['overview']}", ""]
    for group in view["groups"]:
        lines.append(f"• {group['name']}: {', '.join(group['topics'])}")
    if view["resources"]:
        lines += ["", "Resources:"] + [f"  - {_format_link(item)}" for item in view["resources"]]
    if view["table"]:
        lines += ["", "Free resource / standard textbook:"]
        for r in view["table"]:
            free = "; ".join(_format_link(item) for item in r["free"])
            lines.append(f"  - {r['topic']}: {free}" + (f"  |  book: {r['textbook']}" if r["textbook"] else ""))
    if view["books"]:
        lines += ["", "Books and more:"] + [f"  - {book}" for book in view["books"]]
    if view["checkpoint"]:
        lines += ["", f"✅ Move on when {view['checkpoint']}"]
    count = len(view["calculators"])
    lines += ["", f"🧮 Calculators for this stage: {count}" + (f" - see /{'math' if view['subject'] == 'math' else view['subject']}"
                                                              f" list" if count else " (coming in a later phase)")]
    return "\n".join(lines)


def format_dependencies():
    """
    What to learn first when subjects depend on each other, as text.

    Inputs:
        None.

    Returns:
        str: The text.
    """
    lines = ["What to learn first when subjects depend on each other:"]
    lines += [f"  {n}. Learn {d['learn']} before {d['before']}." for n, d in enumerate(common.DEPENDENCIES, 1)]
    return "\n".join(lines + ["", common.SCOPE])


def format_agents():
    """
    The shortcut for building AI agents, as text.

    Inputs:
        None.

    Returns:
        str: The text.
    """
    lines = ["Shortcut for building AI agents - take only these pieces, in this order:"]
    for n, step in enumerate(common.AGENT_SHORTCUT, 1):
        lines.append(f"  {n}. {step['step']}")
        lines += [f"       {_format_link(item)}" for item in step["resources"]]
    return "\n".join(lines)


def format_research():
    """
    How to work at research level, as text.

    Inputs:
        None.

    Returns:
        str: The text.
    """
    lines = ["Working at research level - from stage 6 onwards you learn mostly from papers and people:"]
    lines += [f"  {n}. {a['title']}. {a['text']}" for n, a in enumerate(common.RESEARCH_ADVICE, 1)]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# ROADMAP.md
# ---------------------------------------------------------------------------
def _md_link(item):
    """
    One resource as Markdown.

    Inputs:
        item (dict): A link() / web() dict.

    Returns:
        str: "[Name](url)" (plus a 🌐 mark for resources added from the web).
    """
    name = item["name"].replace("[", "(").replace("]", ")")
    text = f"[{name}]({item['url']})" if item["url"] else name
    return text + (f" 🌐 *{item['note']}*" if item["source"] == "web" else "")


def roadmap_markdown():
    """
    The text of ROADMAP.md, generated from the data (tests check that the file matches).

    Inputs:
        None.

    Returns:
        str: Markdown.
    """
    lines = ["# Study roadmap: math, physics, chemistry and computer science", "",
             "<!-- Generated by toolbox.subjects.roadmap.roadmap_markdown() - edit the roadmap modules, not this file. -->",
             "", "## How to use this roadmap", "", common.HOW_TO_USE, "",
             "| Stage | " + " | ".join(SUBJECTS[k]["name"] for k in SUBJECTS) + " |", "|---|" + "---|" * len(SUBJECTS)]
    for stage in STAGES:
        lines.append(f"| {STAGES.index(stage) + 1}. {STAGE_NAMES[stage]} | "
                     + " | ".join(common.OVERVIEW[stage][k] for k in SUBJECTS) + " |")
    lines += ["", "**What to learn first when subjects depend on each other**", ""]
    lines += [f"{n}. Learn {d['learn']} before {d['before']}." for n, d in enumerate(common.DEPENDENCIES, 1)]
    lines += ["", common.SCOPE, "",
              f"**How complete this is.** {common.COMPLETENESS} ("
              + ", ".join(_md_link(item) for item in common.COMPLETENESS_LINKS) + ")", "",
              f"**About the resources.** {common.ABOUT_RESOURCES} 🌐 marks a resource added from the web.", "",
              "**Calculators.** The 🧮 line of each stage counts the assistant's calculators for it (`/math list`, and "
              "the other subjects as they are built).", ""]
    for data in subjects():
        lines += [f"## {data['icon']} {data['name']}", "", data["intro"], ""]
        for stage in data["stages"]:
            view = stage_view(data["key"], stage["stage"])
            lines += [f"### {data['name']} stage {view['position']}: {view['stage_name']}", ""]
            lines += [f"- **{g['name']}:** {', '.join(g['topics'])}" for g in view["groups"]]
            if view["resources"]:
                lines += ["", "**Resources:** " + " · ".join(_md_link(item) for item in view["resources"])]
            if view["table"]:
                lines += ["", "| Topic | Free resource | Standard textbook |", "|---|---|---|"]
                lines += [f"| {r['topic']} | {', '.join(_md_link(item) for item in r['free'])} | {r['textbook']} |"
                          for r in view["table"]]
            if view["books"]:
                lines += ["", "**Books and more:** " + "; ".join(view["books"])]
            if view["checkpoint"]:
                lines += ["", f"**Move on when** {view['checkpoint']}"]
            lines += ["", f"🧮 Calculators for this stage: {len(view['calculators'])}", ""]
    lines += ["## Shortcut for building AI agents", "", "To reach AI agent engineering sooner, take only these pieces, "
              "in this order:", ""]
    for n, step in enumerate(common.AGENT_SHORTCUT, 1):
        extra = ": " + ", ".join(_md_link(item) for item in step["resources"]) if step["resources"] else ""
        lines.append(f"{n}. {step['step']}{extra}")
    lines += ["", "## Working at research level", "", "From stage 6 onwards you learn mostly from papers and people, "
              "not courses.", ""]
    lines += [f"{n}. **{a['title']}.** {a['text']}" for n, a in enumerate(common.RESEARCH_ADVICE, 1)]
    return "\n".join(lines) + "\n"


def write_roadmap_markdown(path=None):
    """
    Write ROADMAP.md (next to README.md).

    Inputs:
        path (str | Path | None): Where to write (None = <project>/ROADMAP.md).

    Returns:
        Path: The file written.
    """
    target = Path(path) if path else Path(__file__).resolve().parents[3] / "ROADMAP.md"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(roadmap_markdown(), encoding="utf-8")
    os.replace(temporary, target)
    return target
