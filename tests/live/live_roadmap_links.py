"""
tests/live/live_roadmap_links.py

LIVE check of every link in the study roadmap (toolbox/subjects/roadmap): resources from the original roadmap
and the free resources added from the open internet. All links are checked at the same time (16 threads, about
a minute). A site that refuses automated checks (HTTP 401/403/429) is reported as "blocks robots", not broken.

    python tests/live/live_roadmap_links.py

Prints a summary and every link that did not answer; exits with 1 when more than 3 links are broken (a few
sites are down now and then).
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the script runs from anywhere.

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

import sys
from collections import Counter

sys.path.insert(0, PROJECT_ROOT)
from toolbox.subjects import roadmap


def main():
    """
    Check every link and print the result.

    Inputs:
        None.

    Returns:
        int: 0 when at most 3 links are broken, else 1.
    """
    rows = roadmap.check_links()
    states = Counter(row["state"] for row in rows)
    print(f"{len(rows)} links: {states['ok']} ok, {states['blocks robots']} block robots, {states['broken']} broken")
    for row in rows:
        if row["state"] != "ok":
            print(f"  {row['state']:<14} {row['status']!s:<12} {row['url']}  ({row['source']}; {', '.join(row['used_in'])})")
    return 0 if states["broken"] <= 3 else 1


if __name__ == "__main__":
    sys.exit(main())
