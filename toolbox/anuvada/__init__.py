"""
toolbox/anuvada/__init__.py

The rules-first translator behind the अनुवाद page and /translate: everything that can be worked out by rules,
the same way every time, before IndicTrans2 or an AI model is asked.

Modules:
    normalise.py  - layer 0: Unicode, invisible characters, dandas, spaces (every change reported).
    memory.py     - layer 2: approved translations, the project phrase book of famous verses and phrases,
                    near matches of known verses with the letters that differ.
    sanskrit.py   - layers 1 and 3: Sanskrit sandhi-viccheda by reverse sandhi checked against vidyut's word
                    list, grammar of every word, spelling repair of unreadable groups.
    lexicon.py    - layer 4: dictionaries (project word list, Monier-Williams, imported Wiktionary lists).
    pipeline.py   - prepare(): the layers in order; reference_for(): what the AI is told; word_table().
    cache.py      - the AI's and IndicTrans2's answers kept, so the same request gives the same translation.

Set-up (once, about 130 MB, all in the git-ignored data/ folder):
    python -m toolbox.anuvada setup      download vidyut's data and build the Monier-Williams dictionary
    python -m toolbox.anuvada status     what is installed
"""

from toolbox.anuvada.pipeline import prepare, reference_for, status, word_table

__all__ = ["prepare", "reference_for", "status", "word_table"]
