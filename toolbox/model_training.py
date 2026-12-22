"""
toolbox/model_training.py

Making the local Ollama model better at the Indian languages, in three levels:

    Level 1 - rishi-indic: a custom Ollama model made from the base model (qwen3:4b-instruct) with a Modelfile:
              the Rishi's instructions for Indian languages (scripts, honorifics, translation rules) and
              settings that suit translation (low temperature, 8,192-token context). It takes seconds.
              Note: the app sends its own instructions with every chat, which replace the Modelfile's - so in
              the app the gain comes from the settings; the instructions help when the model is used directly
              (ollama run rishi-indic).
    Level 2 - retrieval (toolbox/indic_knowledge.py): the model reads the grammar packs, literature cards and
              free texts before answering. This is how it "knows" books and grammar without inventing.
    Level 3 - fine-tuning on Google Colab (notebooks/train_rishi_on_colab.ipynb, data from
              training/build_dataset.py): QLoRA on the base model, exported to GGUF, imported here with
              import_gguf() as rishi-indic-ft. It is KEPT ONLY IF IT SCORES BETTER than the base model in the
              translation benchmark (decide()).

What this file provides:
    BASE_MODEL, MODEL_NAME, FINETUNED_NAME   - the model names.
    modelfile_text(base, ...)                - the text of a Modelfile.
    write_modelfile(name, text, folder)      - save it in data/models/<name>/Modelfile.
    create_model(name, modelfile, runner)    - run "ollama create" (a stand-in runner in tests).
    create_rishi(base, runner)               - level 1 in one call.
    check_gguf(path)                         - is this a GGUF model file?
    import_gguf(path, name, runner)          - level 3 import.
    decide(baseline, candidate, margin)      - keep the trained model only if it is better.
    record(name, entry) / trained_models()   - data/models/trained.json (scores, decisions).
"""

import json
import os
import shutil
import subprocess
from datetime import date
from pathlib import Path

from toolbox.errors import ToolboxError

BASE_MODEL = os.getenv("RISHI_BASE_MODEL", "qwen3:4b-instruct")
MODEL_NAME = "rishi-indic"
FINETUNED_NAME = "rishi-indic-ft"
KEEP_MARGIN = 1.0                   # the trained model must beat the base by this many chrF points on average
CREATE_TIMEOUT = 900                # seconds for "ollama create" (importing a GGUF copies gigabytes)
PARAMETERS = {"temperature": 0.3, "top_p": 0.9, "repeat_penalty": 1.05, "num_ctx": 8192}
RISHI_SYSTEM = (
    "You are the Rishi, a calm and learned guide to the 22 Indian languages of the Eighth Schedule, English and "
    "the world's languages. When you translate, translate the meaning, not word by word; write every Indian "
    "language in its own script (Hindi, Marathi, Nepali, Sanskrit, Bodo, Dogri, Maithili and Konkani in "
    "Devanagari; Tamil, Telugu, Kannada, Malayalam, Bengali, Assamese, Odia, Gujarati and Punjabi (Gurmukhi) in "
    "their own scripts; Urdu, Kashmiri and Sindhi in Perso-Arabic; Santali in Ol Chiki; Manipuri in Meetei "
    "Mayek); keep names, numbers, links and line breaks; use respectful forms (आप, நீங்கள்) unless asked "
    "otherwise; add no comments. When you explain grammar or literature, be short and exact, and say plainly "
    "when you are not sure - never invent authors, dates or word forms. When asked for JSON, answer with JSON only."
)


def models_folder():
    """
    Where model files are kept.

    Inputs:
        None.

    Returns:
        Path: TRAINED_MODELS_DIR, or <project>/data/models (git-ignored).
    """
    if os.environ.get("TRAINED_MODELS_DIR"):
        return Path(os.environ["TRAINED_MODELS_DIR"])
    return Path(__file__).resolve().parents[1] / "data" / "models"


def modelfile_text(base=BASE_MODEL, system=RISHI_SYSTEM, parameters=None):
    """
    The text of an Ollama Modelfile.

    Inputs:
        base (str):               FROM: a model name ("qwen3:4b-instruct") or a GGUF file path.
        system (str | None):      SYSTEM instructions (None = none).
        parameters (dict | None): PARAMETER lines (None = PARAMETERS).

    Returns:
        str: The Modelfile.

    Raises:
        ToolboxError: For an empty base or instructions containing the closing quotes.
    """
    base = str(base or "").strip()
    if not base:
        raise ToolboxError("A Modelfile needs a base model or GGUF file.")
    if system and '"""' in system:
        raise ToolboxError('The instructions must not contain """.')
    lines = [f"FROM {base}"]
    for key, value in (PARAMETERS if parameters is None else parameters).items():
        lines.append(f"PARAMETER {key} {value}")
    if system:
        lines.append(f'SYSTEM """{system}"""')
    return "\n".join(lines) + "\n"


def write_modelfile(name, text, folder=None):
    """
    Save a Modelfile in data/models/<name>/Modelfile.

    Inputs:
        name (str):  The model name (letters, digits, - _ . :).
        text (str):  The Modelfile text.
        folder (str | Path | None): Base folder (None = models_folder()).

    Returns:
        Path: The file.

    Raises:
        ToolboxError: For a bad name.
    """
    import re
    if not re.fullmatch(r"[a-z0-9][a-z0-9._:-]{1,60}", str(name or "")):
        raise ToolboxError("A model name uses lower-case letters, digits and - _ . :")
    target = Path(folder or models_folder()) / name.replace(":", "_") / "Modelfile"
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, target)
    return target


def _run_ollama(arguments, timeout=CREATE_TIMEOUT):
    """
    Run the Ollama program (the default runner).

    Inputs:
        arguments (list[str]): Arguments after "ollama".
        timeout (int):         Seconds to wait.

    Returns:
        tuple[int, str]: (exit code, output).

    Raises:
        ToolboxError: When Ollama is not installed.
    """
    from toolbox import ollama_manager
    program = ollama_manager.find_program()
    if not program:
        raise ToolboxError(ollama_manager.INSTALL_HINT)
    done = subprocess.run([program, *arguments], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def create_model(name, modelfile, runner=None):
    """
    Create (or replace) an Ollama model from a Modelfile: "ollama create NAME -f Modelfile".

    Inputs:
        name (str):                 The model name.
        modelfile (str | Path):     The Modelfile.
        runner (callable | None):   runner(arguments) -> (exit code, output) (tests; None = the real program).

    Returns:
        dict: {"name", "ok": bool, "output": last lines of the output}.
    """
    runner = runner or _run_ollama
    try:
        code, output = runner(["create", name, "-f", str(modelfile)])
    except subprocess.TimeoutExpired:
        return {"name": name, "ok": False, "output": "ollama create took too long."}
    except ToolboxError as error:
        return {"name": name, "ok": False, "output": str(error)}
    except Exception as error:                         # any other failure is reported, not raised
        return {"name": name, "ok": False, "output": f"{type(error).__name__}: {error}"}
    import re
    clean = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", output or "")       # terminal colour / cursor codes
    tail = "\n".join(line.strip() for line in clean.strip().splitlines()[-5:] if line.strip())
    return {"name": name, "ok": code == 0, "output": tail}


def create_rishi(base=BASE_MODEL, runner=None, folder=None):
    """
    Level 1: make the rishi-indic model from the base model.

    Inputs:
        base (str):               The base model (it must be installed in Ollama).
        runner (callable | None): Stand-in runner for tests.
        folder (str | Path | None): Base folder for the Modelfile.

    Returns:
        dict: create_model() result plus "modelfile" (its path).
    """
    path = write_modelfile(MODEL_NAME, modelfile_text(base), folder)
    result = create_model(MODEL_NAME, path, runner)
    if result["ok"]:
        record(MODEL_NAME, {"level": 1, "base": base, "created": date.today().isoformat()}, folder)
    return {**result, "modelfile": str(path)}


def check_gguf(path):
    """
    Check that a file is a GGUF model (the format Ollama imports).

    Inputs:
        path (str | Path): The file.

    Returns:
        Path: The resolved path.

    Raises:
        ToolboxError: When the file is missing, too small or not GGUF.
    """
    file = Path(str(path or "")).expanduser()
    if not file.is_file():
        raise ToolboxError(f"No such file: {file}")
    if file.suffix.lower() != ".gguf":
        raise ToolboxError("The trained model must be a .gguf file (the Colab notebook exports one).")
    if file.stat().st_size < 1_000_000:
        raise ToolboxError("The file is too small to be a model.")
    with open(file, "rb") as handle:
        if handle.read(4) != b"GGUF":
            raise ToolboxError("This is not a GGUF file (it does not start with GGUF).")
    return file.resolve()


def import_gguf(path, name=FINETUNED_NAME, runner=None, folder=None, copy=False):
    """
    Level 3: import a fine-tuned GGUF file into Ollama with the Rishi's instructions and settings.

    Inputs:
        path (str | Path):        The .gguf file (from the Colab notebook).
        name (str):               The Ollama model name.
        runner (callable | None): Stand-in runner for tests.
        folder (str | Path | None): Base folder (Modelfile, optional copy of the file).
        copy (bool):              Copy the file into data/models/<name>/ first.

    Returns:
        dict: create_model() result plus "modelfile".

    Raises:
        ToolboxError: For a missing or invalid GGUF file.
    """
    file = check_gguf(path)
    if copy:
        target = Path(folder or models_folder()) / name.replace(":", "_") / file.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.resolve() != file:
            shutil.copy2(file, target)
        file = target.resolve()
    modelfile = write_modelfile(name, modelfile_text(str(file)), folder)
    result = create_model(name, modelfile, runner)
    if result["ok"]:
        record(name, {"level": 3, "gguf": file.name, "imported": date.today().isoformat()}, folder)
    return {**result, "modelfile": str(modelfile)}


def _average(scores):
    """
    The average of the measured scores (errors left out).

    Inputs:
        scores (dict): {language: {"score", "error"?}}.

    Returns:
        float | None: The average, or None when nothing was measured.
    """
    values = [row["score"] for row in scores.values() if not row.get("error")]
    return round(sum(values) / len(values), 1) if values else None


def decide(baseline, candidate, margin=KEEP_MARGIN):
    """
    Keep a trained model only if it is better than the model it was trained from.

    Inputs:
        baseline (dict):  {language: {"score", "error"?}} of the base model.
        candidate (dict): The same for the trained model.
        margin (float):   chrF points the average must improve by.

    Returns:
        dict: {"keep": bool, "baseline": avg, "candidate": avg, "better": [languages], "worse": [languages],
               "compared": n, "reason": str}.
    """
    common = [k for k in candidate if k in baseline and not candidate[k].get("error") and not baseline[k].get("error")]
    if not common:
        return {"keep": False, "baseline": None, "candidate": None, "better": [], "worse": [], "compared": 0,
                "reason": "No language was measured for both models."}
    base_avg = _average({k: baseline[k] for k in common})
    cand_avg = _average({k: candidate[k] for k in common})
    better = sorted(k for k in common if candidate[k]["score"] > baseline[k]["score"] + margin)
    worse = sorted(k for k in common if candidate[k]["score"] < baseline[k]["score"] - margin)
    keep = cand_avg >= base_avg + margin
    reason = (f"Average chrF {cand_avg} vs {base_avg} over {len(common)} languages: "
              + ("better - keep it." if keep else "not better by at least "
                 f"{margin} points - keep the base model."))
    return {"keep": keep, "baseline": base_avg, "candidate": cand_avg, "better": better, "worse": worse,
            "compared": len(common), "reason": reason}


def _registry(folder=None):
    """
    The file that records trained models.

    Inputs:
        folder (str | Path | None): Base folder.

    Returns:
        Path: data/models/trained.json.
    """
    return Path(folder or models_folder()) / "trained.json"


def trained_models(folder=None):
    """
    The trained models recorded so far.

    Inputs:
        folder (str | Path | None): Base folder.

    Returns:
        dict: {model name: {"level", "base" / "gguf", dates, "scores"?, "decision"?}}.
    """
    try:
        return json.loads(_registry(folder).read_text(encoding="utf-8"))
    except (OSError, ValueError):                      # nothing recorded yet
        return {}


def record(name, entry, folder=None):
    """
    Add or update a model's record (written to a .tmp file first, then renamed).

    Inputs:
        name (str):  The model name.
        entry (dict): Fields to set.
        folder (str | Path | None): Base folder.

    Returns:
        dict: The model's record after the update.
    """
    data = trained_models(folder)
    data[name] = {**data.get(name, {}), **entry}
    path = _registry(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temporary, path)
    return data[name]
