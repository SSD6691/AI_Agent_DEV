"""
toolbox/subjects/roadmap/_build.py

Small builders that turn the roadmap's text into data, so each subject module (math.py, physics.py,
chemistry.py, cs.py) reads almost like the original study roadmap:

    stage("high", groups=\"\"\"
        Number systems: real numbers, irrationals, surds
        Algebra: polynomials, quadratics
    \"\"\", resources=[link("Khan Academy math", "https://www.khanacademy.org/math")],
         checkpoint="...")

What this file provides:
    link(name, url=None)        - one resource from the roadmap (a free link, or a book with url None).
    web(name, url, note)        - a free resource added from the open internet (marked as such).
    row(topic, free, textbook)  - one row of a "free resource / standard textbook" table.
    stage(key, groups, ...)     - one stage of a subject (topic groups, resources, table, books, checkpoint).
    parse_groups(text)          - the "Group: topic, topic" lines -> [{"name", "topics"}].
"""

from toolbox.errors import ToolboxError
from toolbox.subjects import STAGES


def link(name, url=None):
    """
    One resource from the study roadmap itself.

    Inputs:
        name (str):        Its name as the roadmap writes it ("MIT 18.01SC").
        url (str | None):  The free web address (None for books you buy or borrow).

    Returns:
        dict: {"name", "url", "source": "roadmap", "note": ""}.
    """
    return {"name": name, "url": url, "source": "roadmap", "note": ""}


def web(name, url, note=""):
    """
    A free resource added from the open internet (not in the original roadmap); its link was checked live
    when it was added (tests/live/live_roadmap_links.py checks them all again).

    Inputs:
        name (str): Its name ("HyperPhysics").
        url (str):  The web address.
        note (str): What it is good for ("concept maps of all of physics").

    Returns:
        dict: {"name", "url", "source": "web", "note"}.
    """
    return {"name": name, "url": url, "source": "web", "note": note}


def row(topic, free, textbook=""):
    """
    One row of a resources table.

    Inputs:
        topic (str):        The topic ("Linear algebra").
        free (list[dict]):  Free resources (link() results).
        textbook (str):     The standard textbook(s) ("Strang, Introduction to Linear Algebra").

    Returns:
        dict: {"topic", "free", "textbook"}.
    """
    return {"topic": topic, "free": list(free), "textbook": textbook}


def parse_groups(text):
    """
    Turn "Group: topic, topic" lines into topic groups.

    Inputs:
        text (str): One group per line; the group name ends at the first colon; topics are comma separated.

    Returns:
        list[dict]: {"name", "topics": [str]} per group.

    Raises:
        ToolboxError: For a line without a colon (a mistake in the data).
    """
    groups = []
    for raw in str(text or "").strip().splitlines():
        line = raw.strip()
        if not line:
            continue
        if ":" not in line:
            raise ToolboxError(f"Roadmap group line without a colon: {line[:60]}")
        name, topics = line.split(":", 1)
        groups.append({"name": name.strip(), "topics": [t.strip() for t in topics.split(",") if t.strip()]})
    return groups


def stage(key, groups, resources=(), table=(), books=(), note="", checkpoint=""):
    """
    One stage of one subject.

    Inputs:
        key (str):              A stage key (primary ... phd).
        groups (str):           The topic groups, one "Group: topic, topic" per line.
        resources (list[dict]): Resources for the whole stage (link() results).
        table (list[dict]):     Rows of the free-resource / textbook table (row() results).
        books (list[str]):      Standard books named without a link.
        note (str):             Extra advice (for example "NPTEL has full lecture courses").
        checkpoint (str):       "Move on when ..." (without those words).

    Returns:
        dict: {"stage", "groups", "resources", "table", "books", "note", "checkpoint"}.

    Raises:
        ToolboxError: For an unknown stage key.
    """
    if key not in STAGES:
        raise ToolboxError(f"Unknown stage {key!r} in the roadmap data.")
    return {"stage": key, "groups": parse_groups(groups), "resources": list(resources), "table": list(table),
            "books": list(books), "note": note, "checkpoint": checkpoint}
