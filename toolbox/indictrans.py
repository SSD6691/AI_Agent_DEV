"""
toolbox/indictrans.py

An optional, offline translator for the 22 Indian languages and English: AI4Bharat's IndicTrans2 (MIT licence),
the distilled models (200M parameters for English <-> Indian, 320M for Indian <-> Indian). It runs on this
computer - on the GPU when PyTorch sees one, otherwise on the CPU - and costs no tokens.

It is optional on purpose: everything else works without it. To use it:
    1. pip install -r requirements-indictrans.txt          (PyTorch, transformers, sentencepiece)
    2. Accept the model terms once on huggingface.co (the models are "gated") and put a free access token in
       .env as HF_TOKEN.
    3. Download the models: /engines download  (terminal)  or  Admin -> Translation engines  (web).

How a translation works:
    - The text is split into sentences (each script's full stops: . ? ! । ॥ ۔ ᱾ ꯫ ...), line breaks kept.
    - Pre-processing as in AI4Bharat's IndicProcessor: Unicode NFC, and "script unification" - Indian scripts
      that share the Devanagari letter set (Bengali, Tamil, Telugu, Gujarati ...) are written in Devanagari
      for the model (toolbox/languages/transliterate.py); Perso-Arabic, Ol Chiki and Meetei Mayek stay as they
      are. Each sentence gets the language tags the model expects: "eng_Latn tam_Taml <sentence>".
    - One worker at a time uses the model (a lock): a single GPU is fastest with batches, not with
      overlapping calls. Sentences go in batches of BATCH_SIZE (32), sorted by length to waste less padding,
      and come back in the original order.
    - Post-processing: output in Devanagari is written back into the target's own script.

What this file provides:
    MODELS                         - the three model repositories and their folders.
    language_code(key)             - the IndicTrans2 / FLORES code of a language ("tam_Taml").
    direction(source, target)      - "en-indic", "indic-en", "indic-indic" or None (unsupported pair).
    status()                       - packages, token, downloaded models, device, ready or why not.
    ready(direction)               - True when that direction can translate now.
    download_models(...)           - download the models (threads; needs HF_TOKEN).
    split_sentences(text)          - sentences and the separators between them.
    preprocess(...) / postprocess(...) - the text the model sees, and back.
    translate_sentences(...)       - a batch of sentences (the model-level call; tests pass a stand-in).
    translate(text, source, target)- a whole text.
"""

import os
import re
import threading
import unicodedata
from pathlib import Path

from toolbox import parallel
from toolbox.errors import ToolboxError
from toolbox.languages import LANGUAGES, find_language
from toolbox.languages.scripts import main_script, sentence_ends

MODELS = {
    "en-indic": "ai4bharat/indictrans2-en-indic-dist-200M",
    "indic-en": "ai4bharat/indictrans2-indic-en-dist-200M",
    "indic-indic": "ai4bharat/indictrans2-indic-indic-dist-320M",
}
REQUIRED_PACKAGES = ("torch", "transformers", "sentencepiece")
BATCH_SIZE = 32
NUM_BEAMS = 4
MAX_TOKENS = 256
KEEP_SCRIPTS = {"devanagari", "perso_arabic", "ol_chiki", "meetei_mayek", "latin"}   # not unified to Devanagari
ENGINE_LABEL = "IndicTrans2 (offline)"

_LOCK = threading.Lock()            # one worker uses the model at a time
_LOADED = {}                        # direction -> (tokenizer, model, device)


def models_folder():
    """
    Where the models are kept.

    Inputs:
        None.

    Returns:
        Path: INDICTRANS_DIR, or <project>/data/models/indictrans2 (git-ignored).
    """
    if os.environ.get("INDICTRANS_DIR"):
        return Path(os.environ["INDICTRANS_DIR"])
    return Path(__file__).resolve().parents[1] / "data" / "models" / "indictrans2"


def _model_path(direction):
    """
    The local folder of one model.

    Inputs:
        direction (str): A MODELS key.

    Returns:
        Path: The folder.
    """
    return models_folder() / MODELS[direction].split("/")[-1]


def language_code(key):
    """
    The IndicTrans2 (FLORES-200) code of a language.

    Inputs:
        key (str): A language key or name ("tamil", "English").

    Returns:
        str | None: "tam_Taml", "eng_Latn" ... or None when IndicTrans2 does not cover the language.
    """
    found = find_language(key) if key else None
    if found == "english":
        return "eng_Latn"
    data = LANGUAGES.get(found or "", {})
    if data.get("group") != "indian":
        return None
    codes = data.get("flores") or []
    return codes[0] if codes else None


def direction(source, target):
    """
    Which model translates this pair.

    Inputs:
        source (str): Source language key or name.
        target (str): Target language key or name.

    Returns:
        str | None: "en-indic", "indic-en", "indic-indic", or None when IndicTrans2 cannot do the pair.
    """
    src, tgt = language_code(source), language_code(target)
    if not src or not tgt or src == tgt:
        return None
    if src == "eng_Latn":
        return "en-indic"
    if tgt == "eng_Latn":
        return "indic-en"
    return "indic-indic"


def _missing_packages():
    """
    The Python packages IndicTrans2 needs that are not installed.

    Inputs:
        None.

    Returns:
        list[str]: Package names.
    """
    import importlib.util
    return [name for name in REQUIRED_PACKAGES if importlib.util.find_spec(name) is None]


def _device():
    """
    The device the model runs on.

    Inputs:
        None.

    Returns:
        str: "cuda" when PyTorch sees a GPU, otherwise "cpu" ("" when PyTorch is missing).
    """
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:                                  # PyTorch missing or broken
        return ""


def status():
    """
    Whether IndicTrans2 can be used, and why not.

    Inputs:
        None.

    Returns:
        dict: {"packages": bool, "missing": [names], "token": bool, "models": {direction: downloaded?},
               "device": "cuda" | "cpu" | "", "ready": bool (at least one model can run), "reason": str}.
    """
    missing = _missing_packages()
    models = {d: (_model_path(d) / "config.json").is_file() for d in MODELS}
    token = bool(os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN"))
    device = _device() if not missing else ""
    if missing:
        reason = f"Install the packages: pip install -r requirements-indictrans.txt (missing: {', '.join(missing)})."
    elif not any(models.values()):
        reason = ("Download the models (/engines download or Admin → Translation engines)"
                  + ("." if token else " - first accept the model terms on huggingface.co and set HF_TOKEN."))
    else:
        reason = "Ready." if all(models.values()) else "Ready for the downloaded directions."
    return {"packages": not missing, "missing": missing, "token": token, "models": models, "device": device,
            "ready": not missing and any(models.values()), "reason": reason}


def ready(which=None):
    """
    Whether a direction (or any) can translate now.

    Inputs:
        which (str | None): A MODELS key, or None for "any direction".

    Returns:
        bool: True when the packages are installed and the model is downloaded.
    """
    info = status()
    if not info["packages"]:
        return False
    return info["models"].get(which, False) if which else any(info["models"].values())


def download_models(directions=None, token=None, on_progress=None, downloader=None):
    """
    Download IndicTrans2 models from Hugging Face (in parallel threads).

    Inputs:
        directions (list[str] | None): MODELS keys (None = all three).
        token (str | None):            Hugging Face access token (None = HF_TOKEN from the environment).
        on_progress (callable | None): Called with each result dict.
        downloader (callable | None):  downloader(repo_id, local_dir, token) (tests pass a stand-in; None =
                                       huggingface_hub.snapshot_download).

    Returns:
        list[dict]: {"direction", "status": "ok" | "skipped" | "error", "error"} per model.

    Raises:
        ToolboxError: For unknown directions, or when huggingface_hub is missing.
    """
    chosen = list(MODELS) if not directions else list(directions)
    unknown = [d for d in chosen if d not in MODELS]
    if unknown:
        raise ToolboxError(f"Unknown model(s): {', '.join(unknown)}. Known: {', '.join(MODELS)}")
    token = token or os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if downloader is None:
        try:
            from huggingface_hub import snapshot_download
        except ImportError as error:
            raise ToolboxError("Install the packages first: pip install -r requirements-indictrans.txt") from error

        def downloader(repo_id, local_dir, hf_token):
            """Download one model repository. Inputs: repo id, folder, token. Returns: the folder."""
            return snapshot_download(repo_id=repo_id, local_dir=str(local_dir), token=hf_token)

    def one(which):
        """Download one model. Inputs: a direction. Returns: a result dict."""
        folder = _model_path(which)
        if (folder / "config.json").is_file():
            result = {"direction": which, "status": "skipped", "error": ""}
        else:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                downloader(MODELS[which], folder, token)
                if not (folder / "config.json").is_file():
                    raise ToolboxError("the download finished without the model files")
                result = {"direction": which, "status": "ok", "error": ""}
            except Exception as error:                 # one failed model must not stop the others
                text = str(error)
                if "401" in text or "403" in text or "gated" in text.lower():
                    text = ("access refused - accept the model terms on huggingface.co with your account and set "
                            "HF_TOKEN")
                result = {"direction": which, "status": "error", "error": f"{type(error).__name__}: {text[:300]}"}
        if on_progress:
            try:
                on_progress(result)
            except Exception:                          # a progress display must not break downloads
                pass
        return result

    return [value if status_ == "ok" else {"direction": which, "status": "error", "error": str(value)}
            for which, (status_, value) in zip(chosen, parallel.map_threads(one, chosen, workers=3))]


# ---------------------------------------------------------------------------
# Text handling
# ---------------------------------------------------------------------------
def split_sentences(text):
    """
    Split a text into sentences, keeping what separates them (spaces, line breaks).

    Inputs:
        text (str): The text.

    Returns:
        tuple[list[str], list[str]]: (sentences, separators) - separators[i] follows sentences[i].
    """
    marks = re.escape("".join(sorted(sentence_ends())))
    pieces = re.split(rf"((?<=[{marks}])\s+|\n+)", text.strip())
    sentences, separators = [], []
    for index, piece in enumerate(pieces):
        if index % 2 == 0:
            sentences.append(piece)
        else:
            separators.append(piece)
    separators.append("")
    keep = [(s, sep) for s, sep in zip(sentences, separators)]
    return [s for s, _ in keep], [sep for _, sep in keep]


def _script_of_language(key):
    """
    The main script of a language key ("tamil" -> "tamil", "assamese" -> "assamese").

    Inputs:
        key (str): A language key.

    Returns:
        str: A script key.
    """
    return (LANGUAGES.get(key, {}).get("scripts") or ["latin"])[0]


def preprocess(sentence, source, target):
    """
    The text the model sees: NFC, script unification, language tags.

    Inputs:
        sentence (str): One sentence.
        source (str):   Source language key.
        target (str):   Target language key.

    Returns:
        str: "src_code tgt_code sentence".
    """
    from toolbox.languages.transliterate import transliterate
    text = " ".join(unicodedata.normalize("NFC", sentence).split())
    script = main_script(text) if text else ""
    if source != "english" and script and script not in KEEP_SCRIPTS:
        try:
            text = transliterate(text, "devanagari", language=source)["text"]
        except Exception:                              # unification is an optimisation, not a must
            pass
    return f"{language_code(source)} {language_code(target)} {text}"


def postprocess(text, target):
    """
    Write the model's output in the target's own script (it answers in Devanagari for unified scripts).

    Inputs:
        text (str):   The model's output.
        target (str): Target language key.

    Returns:
        str: The text in the target script.
    """
    from toolbox.languages.transliterate import transliterate
    text = unicodedata.normalize("NFC", " ".join(str(text or "").split()))
    wanted = _script_of_language(target)
    if target != "english" and wanted not in KEEP_SCRIPTS and main_script(text) == "devanagari":
        try:
            return transliterate(text, target, language=target)["text"]
        except Exception:                              # better Devanagari than nothing
            return text
    return text


# ---------------------------------------------------------------------------
# The model
# ---------------------------------------------------------------------------
def _load(which):
    """
    Load (once) the tokenizer and model of a direction.

    Inputs:
        which (str): A MODELS key.

    Returns:
        tuple: (tokenizer, model, device).

    Raises:
        ToolboxError: When packages or model files are missing, or loading fails.
    """
    if which in _LOADED:
        return _LOADED[which]
    if _missing_packages():
        raise ToolboxError(status()["reason"])
    folder = _model_path(which)
    if not (folder / "config.json").is_file():
        raise ToolboxError(f"The IndicTrans2 model for {which} is not downloaded: /engines download")
    try:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        device = _device() or "cpu"
        tokenizer = AutoTokenizer.from_pretrained(str(folder), trust_remote_code=True)
        model = AutoModelForSeq2SeqLM.from_pretrained(str(folder), trust_remote_code=True,
                                                      dtype=torch.float16 if device == "cuda" else torch.float32)
        model = model.to(device).eval()
    except Exception as error:
        raise ToolboxError(f"IndicTrans2 could not be loaded: {type(error).__name__}: {str(error)[:300]}") from error
    _LOADED[which] = (tokenizer, model, device)
    return _LOADED[which]


def _generate(which, batch):
    """
    Run the model on one batch of pre-processed sentences.

    Inputs:
        which (str): A MODELS key.
        batch (list[str]): Pre-processed sentences.

    Returns:
        list[str]: The raw outputs.
    """
    import torch
    tokenizer, model, device = _load(which)
    inputs = tokenizer(batch, truncation=True, padding="longest", max_length=MAX_TOKENS, return_tensors="pt",
                       return_attention_mask=True).to(device)
    with torch.no_grad():
        output = model.generate(**inputs, use_cache=True, min_length=0, max_length=MAX_TOKENS, num_beams=NUM_BEAMS,
                                num_return_sequences=1)
    switch = getattr(tokenizer, "_switch_to_target_mode", None)
    if callable(switch):                               # older IndicTrans2 tokenizers decode in "target mode"
        switch()
    try:
        return tokenizer.batch_decode(output, skip_special_tokens=True, clean_up_tokenization_spaces=True)
    finally:
        back = getattr(tokenizer, "_switch_to_input_mode", None)
        if callable(back):
            back()


def translate_sentences(sentences, source, target, generate=None, batch_size=BATCH_SIZE):
    """
    Translate a list of sentences (batched, one worker at a time, order kept).

    Inputs:
        sentences (list[str]): The sentences (empty ones stay empty).
        source (str):          Source language key or name.
        target (str):          Target language key or name.
        generate (callable | None): generate(direction, batch) -> outputs (tests pass a stand-in; None = model).
        batch_size (int):      Sentences per batch.

    Returns:
        list[str]: The translations, in order.

    Raises:
        ToolboxError: For an unsupported pair or when the model cannot run.
    """
    src, tgt = find_language(source), find_language(target)
    which = direction(src, tgt)
    if not which:
        raise ToolboxError(f"IndicTrans2 cannot translate {source} → {target} (it covers the 22 Indian languages "
                           "and English).")
    generate = generate or _generate
    order = sorted((i for i, s in enumerate(sentences) if s.strip()), key=lambda i: len(sentences[i]))
    results = [""] * len(sentences)
    with _LOCK:
        for start in range(0, len(order), batch_size):
            chunk = order[start:start + batch_size]
            outputs = generate(which, [preprocess(sentences[i], src, tgt) for i in chunk])
            for index, output in zip(chunk, outputs):
                results[index] = postprocess(output, tgt)
    return results


def translate(text, source, target, generate=None):
    """
    Translate a whole text with IndicTrans2 (sentences and line breaks kept).

    Inputs:
        text (str):   The text.
        source (str): Source language key or name.
        target (str): Target language key or name.
        generate (callable | None): Stand-in model for tests.

    Returns:
        str: The translation.

    Raises:
        ToolboxError: For an unsupported pair or when the model cannot run.
    """
    sentences, separators = split_sentences(str(text or ""))
    translated = translate_sentences(sentences, source, target, generate=generate)
    return "".join(t + sep for t, sep in zip(translated, separators)).strip()
