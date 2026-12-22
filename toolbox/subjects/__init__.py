"""
toolbox/subjects/__init__.py

The four study subjects - mathematics, physics, chemistry and computer science - and the six stages of the
study roadmap (primary school -> PhD). Everything that is shared between the subjects lives here: names, icons,
stage order, the aliases people type ("uni", "grad", "class 10", "advanced" ...), and how the maths library's
older levels map onto the roadmap's stages.

The roadmap itself (topics, resources, checkpoints, prerequisites) is in toolbox/subjects/roadmap/. The
calculators for each subject register in the shared operation registry of toolbox/maths/_core.py with a
"subject" field.

What this file provides:
    SUBJECTS                  - key -> {"name", "icon", "intro"}.
    STAGES                    - the six stage keys in order.
    STAGE_NAMES               - key -> readable name ("High school").
    LEVEL_TO_STAGE            - the maths library's levels -> roadmap stages ("advanced" -> "masters").
    subject_key(text)         - "Physics", "phys", "CS", "comp sci" -> "physics" / "cs" (or None).
    stage_key(text)           - "uni", "class 11", "grad", "PhD" -> a stage key (or None).
    require_subject / require_stage - the same, raising a helpful ToolboxError.
"""

import re

from toolbox.errors import ToolboxError

SUBJECTS = {
    "math": {"name": "Mathematics", "icon": "➗",
             "intro": "Math is the backbone of the other three subjects, so keep it one step ahead of them."},
    "physics": {"name": "Physics", "icon": "⚛️",
                "intro": "Physics is learned by solving problems, so spend at least as much time on exercises as on "
                         "reading."},
    "chemistry": {"name": "Chemistry", "icon": "⚗️",
                  "intro": "Chemistry splits into physical, organic, inorganic, analytical and biological branches "
                           "from university onwards, and laboratory work matters at every stage."},
    "cs": {"name": "Computer science", "icon": "💻",
           "intro": "Computer science needs both theory and practice, so build one project of your own at every "
                    "stage."},
}
STAGES = ("primary", "middle", "high", "university", "masters", "phd")
STAGE_NAMES = {"primary": "Primary school", "middle": "Middle school", "high": "High school",
               "university": "University core", "masters": "Master's", "phd": "PhD"}
LEVEL_TO_STAGE = {"general": "high", "primary": "primary", "middle": "middle", "high": "high",
                  "university": "university", "advanced": "masters", "ml": "masters", "masters": "masters",
                  "phd": "phd"}

_SUBJECT_ALIASES = {
    "math": ("math", "maths", "mathematics", "ganit", "गणित"),
    "physics": ("physics", "phys", "phy", "bhautiki", "भौतिकी"),
    "chemistry": ("chemistry", "chem", "rasayan", "रसायन", "chemical"),
    "cs": ("cs", "computer science", "compsci", "comp sci", "computing", "computer", "programming", "coding"),
}
_STAGE_ALIASES = {
    "primary": ("primary", "primary school", "elementary", "stage 1", "1"),
    "middle": ("middle", "middle school", "stage 2", "2"),
    "high": ("high", "high school", "secondary", "senior secondary", "stage 3", "3", "school"),
    "university": ("university", "uni", "undergraduate", "ug", "college", "bachelor", "bachelors", "bsc", "btech",
                   "university core", "stage 4", "4"),
    "masters": ("masters", "master", "master's", "msc", "mtech", "graduate", "grad", "postgraduate", "pg",
                "advanced", "stage 5", "5"),
    "phd": ("phd", "ph.d", "ph.d.", "doctorate", "doctoral", "research", "stage 6", "6"),
}


def _norm(text):
    """
    Normalise typed text for alias lookups.

    Inputs:
        text (str): Anything typed.

    Returns:
        str: Lower case, single spaces, without most punctuation.
    """
    return " ".join(re.sub(r"[^\w.' ]+", " ", str(text or "").casefold()).split())


def subject_key(text):
    """
    The subject a word names.

    Inputs:
        text (str): "Physics", "phys", "CS", "maths" ...

    Returns:
        str | None: A SUBJECTS key, or None when nothing matches.
    """
    wanted = _norm(text)
    for key, aliases in _SUBJECT_ALIASES.items():
        if wanted in aliases:
            return key
    return None


def stage_key(text):
    """
    The stage a word names, including school classes ("class 7" -> middle, "class 11" -> high).

    Inputs:
        text (str): "uni", "class 10", "grad", "PhD", "advanced" ...

    Returns:
        str | None: A STAGES key, or None when nothing matches.
    """
    wanted = _norm(text)
    found = re.fullmatch(r"(?:class|grade|std|standard)\s*(\d{1,2})", wanted)
    if found:
        number = int(found.group(1))
        return "primary" if number <= 5 else "middle" if number <= 8 else "high" if number <= 12 else None
    for key, aliases in _STAGE_ALIASES.items():
        if wanted in aliases:
            return key
    return None


def require_subject(text):
    """
    Like subject_key(), but raise a helpful error when nothing matches.

    Inputs:
        text (str): The typed subject.

    Returns:
        str: The subject key.

    Raises:
        ToolboxError: For unknown subjects.
    """
    key = subject_key(text)
    if not key:
        raise ToolboxError(f"Unknown subject {text!r}. Choose: math, physics, chemistry or cs.")
    return key


def require_stage(text):
    """
    Like stage_key(), but raise a helpful error when nothing matches.

    Inputs:
        text (str): The typed stage.

    Returns:
        str: The stage key.

    Raises:
        ToolboxError: For unknown stages.
    """
    key = stage_key(text)
    if not key:
        raise ToolboxError(f"Unknown stage {text!r}. Choose: {', '.join(STAGES)} (or 'class 7', 'uni', 'grad').")
    return key
