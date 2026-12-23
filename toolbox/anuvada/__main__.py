"""
toolbox/anuvada/__main__.py

Command line for the rules-first translator's data (run from the project folder):
    python -m toolbox.anuvada setup              download vidyut's data (about 80 MB) and build the
                                                 Monier-Williams dictionary (downloads about 50 MB)
    python -m toolbox.anuvada status             what is installed
    python -m toolbox.anuvada analyse TEXT       the Sanskrit word analysis of a text
    python -m toolbox.anuvada wiktionary LANGUAGE FILE.jsonl   import a kaikki.org Wiktionary file
"""

import json
import sys

from toolbox.errors import ToolboxError


def main(argv=None):
    """
    Run one command.

    Inputs:
        argv (list[str] | None): The arguments (None = sys.argv[1:]).

    Returns:
        int: 0 on success, 1 on an error, 2 for wrong usage.
    """
    from toolbox.anuvada import lexicon, pipeline, sanskrit
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in ("setup", "status", "analyse", "wiktionary"):
        print(__doc__)
        return 2
    try:
        if args[0] == "setup":
            if not sanskrit.ready():
                print("Downloading vidyut's data ...")
                print(sanskrit.setup())
            print("Building the Monier-Williams dictionary ...")
            print(lexicon.build_monier_williams())
        elif args[0] == "analyse":
            result = sanskrit.analyse(" ".join(args[1:]))
            print(json.dumps(pipeline.word_table({"analysis": result}), ensure_ascii=False, indent=1))
            if result["repairs"]:
                print("Repairs:", result["repairs"])
        elif args[0] == "wiktionary":
            if len(args) != 3:
                print("Usage: python -m toolbox.anuvada wiktionary LANGUAGE FILE.jsonl")
                return 2
            print(lexicon.import_wiktionary(args[1], args[2]))
        else:
            print(json.dumps(pipeline.status(), ensure_ascii=False, indent=1, default=str))
        return 0
    except ToolboxError as error:
        print(f"Error: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
