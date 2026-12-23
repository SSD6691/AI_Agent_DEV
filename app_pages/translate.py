"""
app_pages/translate.py

The अनुवाद (Anuvāda, "translation") page of the web app, in the Vedic look (signed-in users). Its name is shown
only in Devanagari. It has two tabs: Translate and Script converter. Urdu is not offered on this page (the chat
still translates Urdu).

What the page shows:
    Header         - a toran (garland) along the top, the OM-in-a-lotus emblem, ॥ अनुवाद ॥, and a public-domain
                     motto of the day with its meaning; a switch between Prabhāta (dawn) and Sandhyā (dusk).
    Watermark      - a Vedic mantra in large, very faint letters behind the page (the Gāyatrī mantra at dawn,
                     the Śānti mantra at dusk), named with its meaning at the bottom; "ॐ Mantra watermark"
                     switches it off. Not shown with the "Standard" page look.
    Translate tab  - the text (5,000 characters at most); From: "Detect automatically" or any language;
                     To: up to 5 languages (any other language can be typed in, best effort); tone; words to
                     keep; quality check (translated back into English); word meanings. Results appear on
                     palm-leaf cards in the right font and direction, with a romanised line for Indian
                     languages, notes and warnings, and a copy box. ⇄ swaps the languages and moves the
                     translation into the text box. Download: PDF (the only download format of the web app). The last 10 translations
                     of this visit are listed.
                     Input: "Type or paste" (5,000 characters) or "Upload a file" (any type the document reader
                     supports - Word, PDF, Excel, PowerPoint, CSV, text, pictures with OCR ...; 25 MB, 20,000
                     characters, read by toolbox/page_files.py).
                     Rules first: "📏 What the rules found" shows the clean-up, spelling repairs, a recognised
                     verse and - after sandhi-viccheda - the meaning of every word (stem or root, grammar,
                     dictionary); each card says who translated it (📏 rules, 💾 saved answer, 🤖 engine);
                     "Mark as correct" keeps a translation so the same text is translated that way next time.
    Ask, one by one - many requests typed, pasted, uploaded (any file type; Excel: one per row) or read from a
                     database table (read-only, webui/db_input.py), each
                     understood and answered on its own (toolbox/anuvada/questions.py): "Translate … into Tamil
                     and Hindi", "What is 'thank you' in Bengali?", "Meaning of कर्मण्येवाधिकारस्ते", "Write …
                     in Telugu script", "Split the sandhi in …", or plain text (into the chosen languages).
                     Order: the rules -> IndicTrans2 (when installed) -> the local Ollama model (45 s) -> OpenAI.
                     All requests run at the same time; one card per request appears in order with its steps
                     (clean-up, sandhi equations in LaTeX, word meanings, who translated), the time and the
                     tokens. Every answer is saved (page_results). Download: one PDF.
    Script converter tab - finds the language of a text and writes it in another script or romanisation
                     (rules only, no AI). "Every script at once" writes it in 43 scripts in parallel
                     (toolbox/anuvada/all_scripts.py): the 21 Indian languages of this page, old Indian
                     scripts (Brahmi, Grantha, Sharada, Siddham, Modi, Newa, Tirhuta), the scripts of other
                     countries (Sinhala, Thai, Lao, Khmer, Burmese, Tibetan, Javanese, Balinese, Cyrillic,
                     Greek, Armenian, Georgian, Hebrew, Arabic, Japanese katakana, Korean hangul, Chinese
                     Pinyin-style) and the romanisations; ≈ marks a script that cannot show every sound.
                     The cards can be downloaded as one PDF.

Urdu on this page:
    - It is left out of the From, To and script lists (EXCLUDED_LANGUAGES).
    - Typing it into To, or giving a text the rules detect as Urdu, gives a short message instead of a
      translation, so no tokens are spent. The Perso-Arabic script stays, for Kashmiri and Sindhi.

How it works:
    - The translation runs through toolbox/translator.py with this visitor's AI provider chain, so the
      token allowance, usage records and the OpenAI -> Ollama fallback work exactly as in the chat. The
      pieces and target languages are translated in parallel inside the translator.
    - While it works, a diya (oil lamp) flickers (still for visitors who prefer reduced motion).
    - Every text from the AI or the user is HTML-escaped before it is shown.
    - The grammar course, alphabets, practice and literature are no longer on this page; their code and the
      chat commands (/grammar, /alphabet, /books, /ask-book ...) are unchanged.

This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import datetime
import time

import streamlit as st

import assistant_5 as a5
from toolbox import ToolboxError, ai_provider, chat_export, indictrans, role_themes, translator, vedic_theme
from toolbox import math_latex
from toolbox.anuvada import all_scripts
from toolbox import languages as langs
from toolbox.languages import detect as ldetect, transliterate as ltrans
from toolbox.languages.scripts import SCRIPTS
from webui import history, indic_fonts, rich_output, session

PAGE_NAME = "अनुवाद"
EXCLUDED_LANGUAGES = {"urdu"}            # not offered on this page (the chat still has them)
EXCLUDED_MESSAGE = "Urdu is not offered on the अनुवाद page."
MAX_CHARS = 5000
FILE_MAX_CHARS = 20000                   # an uploaded file (the translator cuts it into pieces, in parallel)
MAX_TARGETS = 5
HISTORY_SIZE = 10
SAMPLE_SHLOKA = ("कर्मण्येवाधिकारस्ते मा फलेषु कदाचन ।\n"
                 "मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि ॥ २.४७ ॥")       # Bhagavad Gītā 2.47 (public domain)
# Scripts the single-script list offers besides transliterate.TARGETS (Burmese is already there as "myanmar").
EXTRA_SCRIPTS = [key for key in all_scripts.TARGET_INFO
                 if key not in ltrans.TARGETS and key not in ("kashmiri", "sindhi", "burmese")]
ENGINE_LABELS = {"auto": "Auto", "ai": "AI (OpenAI / local)", "indictrans": "IndicTrans2 (offline)"}
BADGE_ICONS = {"good": "🟢", "fair": "🟡", "weak": "🔴"}
TONE_LABELS = {"neutral": "Natural", "formal": "Formal", "informal": "Friendly", "respectful": "Respectful"}


# ---------------------------------------------------------------------------
# Look and header
# ---------------------------------------------------------------------------
def apply_vedic_look():
    """
    Draw the Vedic look (dawn or dusk) with the visitor's text size; the "Standard" page look is respected.

    Inputs:
        None (reads the session).

    Returns:
        bool: True for the dusk (dark) look.
    """
    ss = st.session_state
    session.sync_preferences()
    ss.setdefault("anuvada_time", "dawn")
    ss.setdefault("anuvada_watermark", True)
    dark = ss.anuvada_time == "dusk"
    try:
        st.html(role_themes.css(vedic_theme.look_for(ss.anuvada_time), font_size=ss.pref_font, mode=ss.pref_look))
        # the mantra watermark belongs to the Vedic look: not with the "Standard" page look, or when switched off
        watermark = bool(ss.anuvada_watermark) and ss.get("pref_look", "role") == "role"
        st.html(vedic_theme.page_css(dark, watermark=watermark))
        st.logo(vedic_theme.emblem_svg(96, dark), size="large")
    except Exception:                                   # a look must never break the page
        pass
    return dark


def header(dark):
    """
    The page header and the dawn/dusk switch.

    Inputs:
        dark (bool): Dusk colours.

    Returns:
        None.
    """
    st.html(vedic_theme.header_html(dark))
    look_col, mark_col = st.columns([3, 2], vertical_alignment="center")
    look_col.segmented_control("Look", list(vedic_theme.LOOK_LABELS), format_func=vedic_theme.LOOK_LABELS.get,
                               key="anuvada_time", required=True, label_visibility="collapsed")
    chosen = vedic_theme.mantra(dark)
    mark_col.toggle("ॐ Mantra watermark", key="anuvada_watermark",
                    help=f"{chosen['name']} ({chosen['source']}) faintly behind the page: the Gāyatrī mantra at "
                         "dawn, the Śānti mantra at dusk.")


# ---------------------------------------------------------------------------
# Translation
# ---------------------------------------------------------------------------
def language_keys():
    """
    Every language key offered on this page, Indian first, then world languages and neighbours (Urdu left out).

    Inputs:
        None.

    Returns:
        list[str]: Keys.
    """
    return [row["key"] for row in langs.languages() if row["key"] not in EXCLUDED_LANGUAGES]


def excluded(value):
    """
    Whether a chosen or typed language is one this page does not offer ("urdu", "Urdu", "ur", "اردو" ...).

    Inputs:
        value (str): A language key or a typed name.

    Returns:
        bool: True for an excluded language.
    """
    name = str(value).strip()
    if name.lower().endswith("(best effort)"):        # a typed name can come back with its label
        name = name[: -len("(best effort)")].strip()
    try:
        return (langs.find_language(name) or name.lower()) in EXCLUDED_LANGUAGES
    except Exception:                                  # an odd typed name is simply not excluded
        return False


def detected_excluded(text, source):
    """
    Whether the text to translate is in an excluded language: chosen under From, or detected by the rules
    (no AI) with certainty when From is "Detect automatically".

    Inputs:
        text (str):   The text.
        source (str): "auto" or a language key.

    Returns:
        bool: True when the text is Urdu.
    """
    if source != "auto":
        return source in EXCLUDED_LANGUAGES
    try:
        found = ldetect.detect(text)
        return found["language"] in EXCLUDED_LANGUAGES and bool(found["certain"])
    except Exception:                                  # detection problems are left to the translator
        return False


def target_label(value):
    """
    How a target is shown in the "To" list (typed-in languages are shown as typed).

    Inputs:
        value (str): A language key or a typed name.

    Returns:
        str: The label.
    """
    return langs.label(value) if value in langs.LANGUAGES else f"{value} (best effort)"


def run_translation(text, targets, source, tone, keep, quality_check, gloss, engine="auto", max_chars=MAX_CHARS):
    """
    Translate with this visitor's AI chain, recording the tokens under "translate".

    Inputs:
        text (str):            The text.
        targets (list[str]):   Language keys or typed names.
        source (str):          "auto" or a language key.
        tone (str):            A translator.TONES key.
        keep (list[str]):      Words not to translate.
        quality_check (bool):  Translate back into English.
        gloss (bool):          Word meanings.
        engine (str):          "auto", "ai" or "indictrans".
        max_chars (int):       Longest text accepted (typed text 5,000; an uploaded file 20,000).

    Returns:
        dict: translator.translate() result (with "rules": what the rules worked out).

    Raises:
        ToolboxError: When the request is invalid, or no AI is configured and the rules cannot answer.
    """
    ss = st.session_state
    chain = ss.get("chain")                            # None: the rules (and IndicTrans2) may still answer
    started = history.timer()
    details = {"source": source, "targets": [str(t) for t in targets], "engine": engine}
    with a5.use_state(ss.engine), ai_provider.capture_usage() as usage:
        recorder = a5.STATE.get("recorder")
        if recorder is not None and chain is not None:
            a5.set_chain_context(chain, recorder.chain_context("translate"))
        try:
            result = translator.translate(text, targets, client=chain, source=source, tone=tone, keep=keep,
                                          quality_check=quality_check, gloss=gloss, max_chars=max_chars,
                                          engine=engine)
        except Exception as error:                     # a failed translation is saved too, then shown
            history.record("anuvada", text, str(error), started=started, usage=usage, ok=False, details=details)
            raise
        finally:
            if recorder is not None and chain is not None:
                a5.set_chain_context(chain, recorder.chain_context("chat"))
        if recorder is not None:
            names = ",".join(str(t) for t in targets)
            a5.record_safely(recorder.command, f"[अनुवाद] /translate to {names} {text[:500]}",
                             translator.format_result(result)[:4000], False)
        a5.save_translation(result, text, "web")
    details["layers"] = [entry.get("layer") for entry in result["results"]]
    history.record("anuvada", text, translator.format_result(result), layer=translation_layer(result),
                   started=started, usage=usage, ok=all(entry["ok"] for entry in result["results"]), details=details)
    remember_targets(targets)
    return result


def translation_layer(result):
    """
    Who translated, when no AI call was made: the rules, a saved answer or IndicTrans2.

    Inputs:
        result (dict): translator.translate() result.

    Returns:
        str: "rules", "cache", "indictrans" or "ai".
    """
    layers = {entry.get("layer") for entry in result.get("results", [])}
    engines = " ".join(e for entry in result.get("results", []) for e in entry.get("engines", []))
    if layers <= {"rules"}:
        return "rules"
    if layers <= {"rules", "saved"}:
        return "cache"
    return "indictrans" if "IndicTrans" in engines else "ai"


def remember_targets(targets):
    """
    Save the visitor's target languages so the page starts with them next time (users.preferred_languages).

    Inputs:
        targets (list[str]): The languages just used.

    Returns:
        None.
    """
    ss = st.session_state
    user = ss.get("user") or {}
    wanted = [str(t) for t in targets][:MAX_TARGETS]
    if not user.get("id") or user.get("preferred_languages") == wanted:
        return
    try:
        from toolbox import database
        database.update_user(user["id"], preferred_languages=wanted)
        ss.user = {**user, "preferred_languages": wanted}
    except Exception:                                  # remembering is a convenience, never an error
        pass


def swap_languages():
    """
    ⇄: make the translation the new text and swap the languages (one known target only).

    Inputs:
        None (reads and changes the session).

    Returns:
        None.
    """
    ss = st.session_state
    result = ss.get("anuvada_result")
    if not result or len(result["results"]) != 1:
        return
    entry = result["results"][0]
    source = result["source"].get("language") or "auto"
    if entry["target"] not in langs.LANGUAGES or not entry["ok"]:
        return
    ss.anuvada_text = entry["text"]
    ss.anuvada_from = entry["target"]
    ss.anuvada_to = [source] if source in langs.LANGUAGES else ["english"]
    ss.anuvada_result = None


def show_result(result):
    """
    Show a translation: the detected source, one palm-leaf card per language, notes, warnings and downloads.

    Inputs:
        result (dict): translator.translate() result.

    Returns:
        None.
    """
    source = result["source"]
    if source.get("language"):
        how = "chosen" if source.get("method") == "chosen" else (
            f"detected, {int(round(source.get('confidence', 0) * 100))}%"
            + ("" if source.get("certain") else " – not sure: choose it under From if this is wrong"))
        st.caption(f"From **{langs.label(source['language'])}** ({how})")
    rules_panel(result.get("rules"))
    st.html('<div class="vedic-divider">॥ ॐ ॥</div>')
    for number, entry in enumerate(result["results"]):
        st.html(indic_fonts.card_html(entry))
        st.caption(layer_line(entry))
        for note in entry["notes"]:                     # AI notes may hold maths, $ or *: drawn safely
            rich_output.caption(note, "ℹ️ ")
        if entry.get("quality"):
            quality = entry["quality"]
            st.caption(f"{BADGE_ICONS.get(quality['badge'], '')} Benchmark quality for this language with "
                       f"{quality['engine']}: **{quality['badge']}** (score {quality['score']}) - see the README, Appendix C")
        if entry["warning"]:
            st.warning(math_latex.step_markdown(entry["warning"]), icon=":material/warning:")
        if entry["errors"]:
            st.error("Some parts could not be translated: " + "; ".join(entry["errors"][:3]))
        if entry["back_translation"]:
            st.caption(f"Back into English: {math_latex.md_escape(entry['back_translation'])}")
        if entry["gloss"]:
            st.dataframe([{"word": g.get("word", ""), "meaning": g.get("meaning", "")} for g in entry["gloss"][:40]],
                         hide_index=True, key=f"anuvada_gloss_{number}")
        left, right = st.columns([3, 2], vertical_alignment="center")
        with left.expander("Copy", icon=":material/content_copy:"):
            st.code(entry["text"], language=None, wrap_lines=True)
        approvable = entry["ok"] and entry.get("layer") != "rules" and bool(result["source"].get("language")) \
            and entry["target"] in langs.LANGUAGES
        right.button("Mark as correct", key=f"anuvada_approve_{number}", icon=":material/task_alt:",
                     on_click=approve_translation, args=(number,), disabled=not approvable,
                     help="Keep this translation: the same text is translated this way next time, without the AI.")
    st.caption(f"{result['pieces']} part(s) · {result['tokens']:,} tokens · {result['seconds']} s")
    downloads(result)


LAYER_TEXT = {"rules": "📏 Worked out by rules – no AI, no tokens", "saved": "💾 Saved answer – the same as last time, "
              "no AI asked", "engine": "🤖 Translated by"}


def layer_line(entry):
    """
    Who translated a result: the rules, a saved answer, or an engine (with the rules' reference).

    Inputs:
        entry (dict): One translator result.

    Returns:
        str: E.g. "📏 Worked out by rules – no AI, no tokens · phrase book".
    """
    layer = entry.get("layer", "engine")
    engines = ", ".join(entry.get("engines") or [])
    if layer == "rules":
        return f"{LAYER_TEXT['rules']} · {engines.replace('📏 Rules', '').strip(' ()') or 'rules'}"
    if layer == "saved":
        return LAYER_TEXT["saved"]
    return f"{LAYER_TEXT['engine']} {engines or 'the AI'}"


def approve_translation(number):
    """
    "Mark as correct": keep a translation in the approved translations (used first next time).

    Inputs:
        number (int): The result's position.

    Returns:
        None (shows a toast).
    """
    ss = st.session_state
    try:
        from toolbox.anuvada import memory
        result = ss.anuvada_result
        entry = result["results"][number]
        memory.approve((ss.get("user") or {}).get("id"), result["source"]["language"], entry["target"],
                       ss.get("anuvada_last_text", ""), entry["text"])
        st.toast("Kept: this text will be translated this way next time.", icon=":material/task_alt:")
    except ToolboxError as error:
        st.toast(str(error), icon=":material/error:")
    except Exception as error:                          # never break the page for a convenience
        st.toast(f"Could not keep it: {type(error).__name__}", icon=":material/error:")


def rules_panel(rules):
    """
    What the rules worked out before any engine: clean-up, repairs, a recognised verse, and the word-meaning
    table after sandhi-viccheda (open for Sanskrit).

    Inputs:
        rules (dict | None): translator.translate()["rules"].

    Returns:
        None.
    """
    if not rules:
        return
    from toolbox.anuvada import pipeline
    rows = pipeline.word_table(rules)
    analysis = rules.get("analysis") or {}
    notes = list(rules.get("changes") or [])
    notes += [f"Spelling repaired: {r['from']} → {r['to']}" for r in rules.get("repairs") or []]
    reference = rules.get("reference")
    if reference:
        notes.append(f"Recognised as {reference['source']}" + ("" if reference["exact"] else
                     " (some letters differ: " + "; ".join(reference["differences"]) + ")"))
    if not rows and not notes and analysis.get("ready", True):
        return
    sanskrit_text = analysis.get("language") == "sanskrit"
    with st.expander("📏 What the rules found (before any AI)", expanded=sanskrit_text and bool(rows)):
        for note in notes:
            st.caption(f"• {math_latex.md_escape(note)}")
        equations = math_latex.sandhi_latex(rules) if sanskrit_text else []
        if equations:                                   # वसुधैव = वसुधा + एव, roots as √गम्, drawn by KaTeX
            st.markdown("**Sandhi**")
            st.markdown("  \n".join(f"${line}$" for line in equations))
        if rows:
            st.markdown("**Words after sandhi-viccheda**" if sanskrit_text else "**Word meanings**")
            st.dataframe(rows, hide_index=True, key="anuvada_word_table",
                         alt="Each word of the text: as written, the sandhi split, the word, its stem or root, its "
                             "grammar and its dictionary meaning",
                         column_config={"meaning": st.column_config.TextColumn("meaning", width="large")})
            if rules.get("literal"):
                st.caption(f"Word by word: {math_latex.md_escape(rules['literal'])}")
        elif sanskrit_text and not analysis.get("ready", True):
            st.caption(f"The Sanskrit word analysis is not installed ({analysis.get('reason')}). An admin can set it "
                       "up under Admin → Translation engines.")


def downloads(result):
    """
    Download the translation as a PDF (every Indian script drawn with its own font). Downloads in the web app
    are always PDF.

    Inputs:
        result (dict): translator.translate() result.

    Returns:
        None.
    """
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
    messages = [{"who": "user", "text": st.session_state.get("anuvada_last_text", ""), "time": "", "qr": [],
                 "secret": False}]
    for entry in result["results"]:
        body = entry["text"] + (f"\n({entry['romanised']})" if entry["romanised"] else "")
        messages.append({"who": "assistant", "text": f"{entry['label']}\n{body}", "time": "", "qr": [],
                         "secret": False})
    chat = chat_export.make_chat(messages, f"{PAGE_NAME} translation", "Rishi", "rishi")
    name = st.session_state.get("anuvada_last_name") or "anuvada"
    st.download_button("Download PDF", data=lambda: chat_export.export(chat, "pdf")[0],
                        file_name=f"{name}_{stamp}.pdf", icon=":material/picture_as_pdf:", key="anuvada_dl_pdf",
                        mime="application/pdf")


def translate_tab(dark):
    """
    The Translate tab.

    Inputs:
        dark (bool): Dusk colours (for the diya message).

    Returns:
        None.
    """
    ss = st.session_state
    keys = language_keys()
    saved = [t for t in ((ss.get("user") or {}).get("preferred_languages") or [])
             if t in langs.LANGUAGES and t not in EXCLUDED_LANGUAGES]
    if ss.get("anuvada_from") in EXCLUDED_LANGUAGES:
        ss.anuvada_from = "auto"
    ss.setdefault("anuvada_to", saved[:MAX_TARGETS] or ["hindi"])
    ss.setdefault("anuvada_history", [])
    mode = st.segmented_control("Input", ["type", "file"], key="anuvada_mode", default="type", required=True,
                                format_func={"type": "✍️ Type or paste", "file": "📄 Upload a file"}.get,
                                label_visibility="collapsed")
    if mode == "file":
        upload_box()
    else:
        st.text_area("Text to translate", key="anuvada_text", max_chars=MAX_CHARS, height=160,
                     placeholder="Type or paste text in any language – it is detected automatically. Rules work "
                                 "first: known verses, phrases and Sanskrit words need no AI.")
    left, middle, right = st.columns([5, 1, 5], vertical_alignment="bottom")
    left.selectbox("From", ["auto"] + keys, key="anuvada_from",
                   format_func=lambda key: "✨ Detect automatically" if key == "auto" else langs.label(key))
    middle.button("⇄", key="anuvada_swap", on_click=swap_languages, help="Swap the languages and translate back",
                  disabled=not (ss.get("anuvada_result") and len(ss.anuvada_result["results"]) == 1))
    right.multiselect("To", keys, key="anuvada_to", max_selections=MAX_TARGETS, format_func=target_label,
                      accept_new_options=True, placeholder="Choose up to 5 languages (or type one)")
    with st.expander("Options", icon=":material/tune:"):
        st.segmented_control("Tone", list(TONE_LABELS), format_func=TONE_LABELS.get, key="anuvada_tone",
                             default="neutral", required=True)
        st.text_input("Words to keep as they are (comma separated)", key="anuvada_keep",
                      placeholder="e.g. Ravi, Acme Ltd")
        st.checkbox("Quality check – translate back into English", key="anuvada_check")
        st.checkbox("Word meanings (gloss)", key="anuvada_gloss")
        offline = indictrans.status()
        st.segmented_control("Engine", list(ENGINE_LABELS), format_func=ENGINE_LABELS.get, key="anuvada_engine",
                             default="auto", required=True,
                             help="Auto: OpenAI, or IndicTrans2 when OpenAI is not available. IndicTrans2 is free and "
                                  "offline (22 Indian languages + English).")
        if not offline["ready"]:
            st.caption(f"IndicTrans2 (offline): not ready - {offline['reason']}")
    if st.button("Translate", type="primary", icon=":material/translate:", key="anuvada_go"):
        upload = ss.get("anuvada_upload") if mode == "file" else None
        text = (upload["text"] if upload else ("" if mode == "file" else ss.get("anuvada_text") or "")).strip()
        targets = list(ss.get("anuvada_to") or [])
        if not text:
            st.warning("Upload a file to translate first." if mode == "file" else "Type the text to translate first.")
        elif not targets:
            st.warning("Choose at least one language under To.")
        elif any(excluded(t) for t in targets):
            st.warning(f"{EXCLUDED_MESSAGE} Choose another language under To.")
        elif detected_excluded(text, ss.get("anuvada_from", "auto")):
            st.warning(f"{EXCLUDED_MESSAGE} The text looks like Urdu, so it was not translated.")
        else:
            done = False
            waiting = st.empty()
            waiting.html(f'<div class="diya-wait">{vedic_theme.diya_svg(44)} <span>Translating into '
                         f'{len(targets)} language(s)…</span></div>')
            try:
                keep = [w.strip() for w in (ss.get("anuvada_keep") or "").split(",") if w.strip()]
                result = run_translation(text, targets, ss.get("anuvada_from", "auto"),
                                         ss.get("anuvada_tone") or "neutral", keep, bool(ss.get("anuvada_check")),
                                         bool(ss.get("anuvada_gloss")), ss.get("anuvada_engine") or "auto",
                                         max_chars=FILE_MAX_CHARS if upload else MAX_CHARS)
                ss.anuvada_result, ss.anuvada_last_text = result, text
                ss.anuvada_last_name = (upload["name"].rsplit(".", 1)[0] + "_translated") if upload else "anuvada"
                ss.anuvada_history.insert(0, {"time": datetime.datetime.now().strftime("%H:%M"), "text": text,
                                              "results": [(e["label"], e["text"]) for e in result["results"]]})
                del ss.anuvada_history[HISTORY_SIZE:]
                done = True
            except ToolboxError as error:
                st.error(str(error))
            except Exception as error:                  # an AI or network problem must not break the page
                st.error(f"The translation failed: {type(error).__name__}: {str(error)[:200]}")
            finally:
                waiting.empty()
            if done:                                    # draw again so ⇄ and the cards match the new result
                st.rerun()
    if ss.get("anuvada_result"):
        show_result(ss.anuvada_result)
    if ss.anuvada_history:
        with st.expander(f"Recent translations ({len(ss.anuvada_history)})", icon=":material/history:"):
            for item in ss.anuvada_history:
                st.markdown(f"**{item['time']}** · {item['text'][:80]}")
                for label, text in item["results"]:
                    st.caption(f"{label}: {text[:120]}")


def upload_box():
    """
    Upload a file to translate - any type the document reader supports (Word, PDF, Excel, PowerPoint, CSV,
    OpenDocument, RTF, HTML, text, pictures with OCR ...): its text is read at once (toolbox/page_files.py) and
    shown in a preview; the translation is downloaded as a PDF.

    Inputs:
        None (stores {"name", "text", "characters", "sections", "truncated", "kind"} in anuvada_upload).

    Returns:
        None.
    """
    from toolbox.anuvada import files
    ss = st.session_state
    upload = st.file_uploader("File to translate", type=files.EXTENSIONS, key="anuvada_file",
                              help=f"Up to {files.MAX_FILE_BYTES // (1024 * 1024)} MB; the first "
                                   f"{FILE_MAX_CHARS:,} characters are translated.")
    if upload is None:
        ss.anuvada_upload = None
        st.caption("Any document, spreadsheet, presentation, text or picture file – its text is read here "
                   "(pictures with OCR). The translation downloads as a PDF.")
        return
    signature = f"{upload.name}|{upload.size}"
    if (ss.get("anuvada_upload") or {}).get("signature") != signature:
        try:
            info = files.read_upload(upload.name, upload.getvalue(), max_chars=FILE_MAX_CHARS)
            ss.anuvada_upload = dict(info, signature=signature)
        except ToolboxError as error:
            ss.anuvada_upload = None
            st.error(str(error), icon=":material/error:")
            return
    info = ss.anuvada_upload
    st.caption(f"📄 {info['name']} · {info['characters']:,} characters in {info['sections']} part(s)"
               + (f" · only the first {FILE_MAX_CHARS:,} characters are translated" if info["truncated"] else ""))
    with st.expander("Preview", icon=":material/visibility:"):
        st.text(info["text"][:3000] + ("…" if len(info["text"]) > 3000 else ""))


# ---------------------------------------------------------------------------
# Ask, one by one
# ---------------------------------------------------------------------------
ASK_EXAMPLES = ("1. Translate 'Good morning, my friend' into Tamil and Hindi\n"
                "2. What is 'thank you' in Bengali?\n"
                "3. Meaning of कर्मण्येवाधिकारस्ते\n"
                "4. Split the sandhi in वसुधैव कुटुम्बकम्\n"
                "5. Write नमस्ते भारत in Telugu script\n"
                "6. सत्यमेव जयते")
ASK_BADGES = {"rules": "📏 Rules (no AI)", "cache": "💾 Saved answer", "indictrans": "🔤 IndicTrans2 (offline)",
              "ollama": "🦙 Ollama", "openai": "🤖 OpenAI", "ai": "🤖 AI", "server": "🖥️ AI server",
              "error": "⚠️ Not answered"}


def use_ask_examples():
    """
    Fill the request box with example requests (a button callback).

    Inputs:
        None.

    Returns:
        None.
    """
    st.session_state.anuvada_ask_text = ASK_EXAMPLES
    st.session_state.anuvada_ask_mode = "type"


def ask_input():
    """
    The request box or the file upload of the "Ask, one by one" tab.

    Inputs:
        None.

    Returns:
        tuple[str, str | None]: (the text, the document kind or None).
    """
    from toolbox import page_files
    ss = st.session_state
    mode = st.segmented_control("Requests", ["type", "file", "db"], key="anuvada_ask_mode", default="type",
                                required=True, format_func={"type": "✍️ Type or paste", "file": "📄 Upload a file",
                                                            "db": "🗄️ From a database"}.get,
                                label_visibility="collapsed")
    if mode == "db":                                   # one request per row of a table (read-only)
        from webui import db_input
        found = db_input.database_box("anuvada_ask", "requests")
        return (found["text"], found["kind"]) if found else ("", None)
    if mode == "type":
        st.text_area("Requests", key="anuvada_ask_text", height=170, max_chars=FILE_MAX_CHARS,
                     placeholder="One request per line, e.g.\n1. Translate 'Good morning' into Tamil and Hindi\n"
                                 "2. Meaning of धर्म\n3. Write नमस्ते in Telugu script")
        st.button("Try example requests", icon=":material/lightbulb:", key="anuvada_ask_examples",
                  on_click=use_ask_examples, type="tertiary")
        return ss.get("anuvada_ask_text") or "", None
    upload = st.file_uploader("File with requests", type=page_files.EXTENSIONS, key="anuvada_ask_file",
                              help="Any document, spreadsheet (one request per row), presentation, text or picture file.")
    if upload is None:
        ss.anuvada_ask_upload = None
        return "", None
    signature = f"{upload.name}|{upload.size}"
    if (ss.get("anuvada_ask_upload") or {}).get("signature") != signature:
        try:
            info = page_files.read_upload(upload.name, upload.getvalue(), max_chars=FILE_MAX_CHARS, purpose="answered")
            ss.anuvada_ask_upload = dict(info, signature=signature)
        except ToolboxError as error:
            ss.anuvada_ask_upload = None
            st.error(str(error), icon=":material/error:")
            return "", None
    info = ss.anuvada_ask_upload
    st.caption(f"📄 {info['name']} · {info['characters']:,} characters")
    return info["text"], info.get("kind")


def show_ask_answer(item):
    """
    One request's card: the request, who answered, the answer (palm-leaf cards), its steps, time and tokens.

    Inputs:
        item (dict): toolbox.anuvada.questions.answer() result.

    Returns:
        None.
    """
    from toolbox.anuvada import questions
    usage = item.get("usage") or {}
    badge = ASK_BADGES.get(item["layer"], item["layer"])
    with st.container(border=True):
        st.markdown(f"**Request {item['number']}** · {questions.KIND_LABELS.get(item['kind'], item['kind'])} · {badge}")
        st.markdown("> " + math_latex.md_escape(item["request"]))
        for translation in item.get("translations") or []:
            st.html(indic_fonts.card_html({"label": translation["label"], "target": translation["target"],
                                           "text": translation["text"], "romanised": translation.get("romanised"),
                                           "engines": translation.get("engines")}))
            for note in translation.get("notes") or []:
                rich_output.caption(note, "ℹ️ ")
        if item.get("script_result"):
            st.html(all_scripts.fonts_css([item["script_result"]]) + all_scripts.card_html(item["script_result"]))
        if item.get("message"):
            (st.info if item["ok"] or item["kind"] == "excluded" else st.error)(item["message"])
        if item.get("steps"):
            with st.expander(f"Steps ({len(item['steps'])})", icon=":material/format_list_numbered:",
                             expanded=item["kind"] in ("sandhi", "meaning")):
                st.markdown("\n".join(f"{n}. {step}" for n, step in enumerate(item["steps"], 1)))
        st.caption(f"{badge} · {item['seconds']} s · {usage.get('input_tokens', 0):,} in / "
                   f"{usage.get('output_tokens', 0):,} out / {usage.get('total_tokens', 0):,} tokens")


def ask_pdf(items):
    """
    All answers of the "Ask, one by one" tab as one PDF.

    Inputs:
        items (list[dict]): questions.answer() results.

    Returns:
        bytes: The PDF.
    """
    from toolbox.anuvada import questions
    messages = []
    for item in items:
        messages.append({"who": "user", "text": f"Request {item['number']}: {item['request']}", "time": "", "qr": [],
                         "secret": False})
        messages.append({"who": "assistant", "text": f"{ASK_BADGES.get(item['layer'], item['layer'])}\n"
                                                     f"{questions.answer_text(item)}", "time": "", "qr": [],
                         "secret": False})
    return chat_export.export(chat_export.make_chat(messages, f"{PAGE_NAME} – answers", "Rishi", "rishi"), "pdf")[0]


def ask_tab():
    """
    The "Ask, one by one" tab: requests (typed or uploaded), the default languages, Answer, the cards and the PDF.

    Inputs:
        None.

    Returns:
        None.
    """
    from toolbox.anuvada import questions
    ss = st.session_state
    text, kind = ask_input()
    keys = language_keys()
    ss.setdefault("anuvada_ask_to", [t for t in (ss.get("anuvada_to") or ["hindi"]) if t in keys][:MAX_TARGETS]
                  or ["hindi"])
    st.multiselect("Translate into (when a request does not name a language)", keys, key="anuvada_ask_to",
                   max_selections=MAX_TARGETS, format_func=target_label)
    requests = [questions.parse_request(r, ss.get("anuvada_ask_to") or []) for r in questions.split_requests(text, kind)]
    left, right = st.columns([2, 1], vertical_alignment="center")
    clicked = left.button(f"Answer {len(requests)} request(s)" if len(requests) > 1 else "Answer", type="primary",
                          icon=":material/translate:", key="anuvada_ask_go", disabled=not requests, width="stretch")
    right.caption("📏 rules · 🔤 IndicTrans2 · 🦙 Ollama · 🤖 OpenAI")
    if clicked:
        ss.anuvada_ask_answers = run_requests(requests)
    elif ss.get("anuvada_ask_answers"):
        for item in ss.anuvada_ask_answers:
            show_ask_answer(item)
    items = ss.get("anuvada_ask_answers") or []
    if items:
        free = sum(1 for i in items if i["layer"] in ("rules", "cache", "indictrans"))
        st.caption(f"{len(items)} answer(s) · {free} without any AI model · "
                   f"{sum((i.get('usage') or {}).get('total_tokens', 0) for i in items):,} tokens")
        row = st.container(horizontal=True)
        row.download_button("Download the answers (PDF)", data=lambda: ask_pdf(items),
                            file_name=f"anuvada_answers_{datetime.datetime.now():%Y%m%d_%H%M}.pdf",
                            mime="application/pdf", icon=":material/picture_as_pdf:", key="anuvada_ask_pdf")
        if row.button("Clear the answers", icon=":material/delete_sweep:", key="anuvada_ask_clear"):
            ss.anuvada_ask_answers = []
            st.rerun()


def run_requests(requests):
    """
    Answer the requests (all at the same time), showing each card as soon as it is ready, in order, and save
    each answer in the visitor's history.

    Inputs:
        requests (list[dict]): From questions.parse_request().

    Returns:
        list[dict]: The answers.
    """
    from toolbox.anuvada import questions
    ss = st.session_state
    chain = ss.get("chain")
    items = []
    progress = st.progress(0.0, text=f"Working on {len(requests)} request(s)…")
    with a5.use_state(ss.engine):
        recorder = a5.STATE.get("recorder")
        if recorder is not None and chain is not None:
            a5.set_chain_context(chain, recorder.chain_context("translate"))
        try:
            for item in questions.answer_stream(requests, chain=chain):
                items.append(item)
                show_ask_answer(item)
                history.record("anuvada", item["request"], questions.answer_text(item),
                               layer=item["layer"] if item["layer"] != "error" else "rules",
                               started=time.perf_counter() - float(item.get("seconds") or 0), usage=item.get("usage"),
                               ok=bool(item["ok"] or item["kind"] == "excluded"), item=item["number"],
                               details={"mode": "ask", "kind": item["kind"], "targets": item.get("targets")})
                progress.progress(len(items) / len(requests), text=f"{len(items)} of {len(requests)} answered")
        finally:
            if recorder is not None and chain is not None:
                a5.set_chain_context(chain, recorder.chain_context("chat"))
    progress.empty()
    return items


# ---------------------------------------------------------------------------
# Script converter
# ---------------------------------------------------------------------------
def target_name(target):
    """
    A readable name for a transliteration target.

    Inputs:
        target (str): A transliterate.TARGETS key or an all_scripts key.

    Returns:
        str: E.g. "Tamil", "Ol Chiki", "IAST", "Greek".
    """
    if target == "perso_arabic":                       # on this page the script is offered for these two
        return "Perso-Arabic (Kashmiri, Sindhi)"
    if target in EXTRA_SCRIPTS:
        return all_scripts.TARGET_INFO[target]["name"]
    return ltrans.ROMANISATIONS.get(target) or SCRIPTS.get(target, {}).get("name", target)


def use_sample():
    """
    Put a well-known śloka (Bhagavad Gītā 2.47) into the text box (a button callback).

    Inputs:
        None.

    Returns:
        None.
    """
    st.session_state.anuvada_script_text = SAMPLE_SHLOKA
    st.session_state.anuvada_script_from = ""


def detect_box(text):
    """
    Show the language and script the rules find in a text.

    Inputs:
        text (str): The text.

    Returns:
        None.
    """
    found = ldetect.detect(text)
    if not found["language"]:
        st.info("No language found – the text has no letters, or its script is not supported.")
        return
    sure = "sure" if found["certain"] else "not sure – a longer text helps"
    script = SCRIPTS.get(found["script"], {}).get("name", found["script"])
    if found["language"] in EXCLUDED_LANGUAGES:
        st.info(f"{script} script · {EXCLUDED_MESSAGE}")
    else:
        st.success(f"{langs.label(found['language'])} · {script} script · "
                   f"{int(found['confidence'] * 100)}% ({sure})")
    for part in found["mixed"]:
        st.caption(f"Also contains {part['name']} ({int(part['share'] * 100)}% of the letters)")


def convert_one(text, target, source):
    """
    Write the text in one script and show it on a card.

    Inputs:
        text (str):          The text.
        target (str):        A target key from the "Write it in" list.
        source (str | None): The romanisation of Latin input.

    Returns:
        None.
    """
    started = history.timer()
    if target in EXTRA_SCRIPTS:
        result = all_scripts.convert(text, target, source=source)
        if not result["converted"]:
            st.info("Nothing to convert. For Latin letters, say which romanisation they use.")
            return
        st.html(all_scripts.fonts_css([result]) + all_scripts.card_html(result))
        notes = [result["note"]] if result["note"] else []
        output = result["text"]
    else:
        result = ltrans.transliterate(text, target, source=source)
        if not result["converted"]:
            st.info("Nothing to convert. For Latin letters, say which romanisation they use.")
            return
        st.html(f'<div class="palm-card"><h4>{target_name(result["target"])}</h4>'
                f'{indic_fonts.text_html(result["text"], result["target"])}</div>')
        notes, output = result["notes"], result["text"]
    history.record("anuvada", text, output, started=started, details={"mode": "script", "target": target})
    for note in notes:
        st.caption(f"ℹ️ {math_latex.md_escape(note)}")
    with st.expander("Copy", icon=":material/content_copy:"):
        st.code(output, language=None, wrap_lines=True)


def convert_everything(text, source):
    """
    Write the text in every script at once (in parallel) and keep the result for this visit.

    Inputs:
        text (str):          The text.
        source (str | None): The romanisation of Latin input.

    Returns:
        None.
    """
    ss = st.session_state
    if detected_excluded(text, "auto"):
        st.info(EXCLUDED_MESSAGE)
        return
    started = history.timer()
    result = all_scripts.convert_all(text, source=source)
    history.record("anuvada", text, all_scripts.as_text(result), started=started,
                   ok=bool(result["converted"]), details={"mode": "every script", "scripts": len(result["results"])})
    if not result["converted"]:
        ss.pop("anuvada_all_result", None)
        st.info("Nothing to convert. Use an Indian script, or say which romanisation Latin letters use.")
        return
    ss.anuvada_all_result = result


def show_everything(result):
    """
    Show the cards of every script, one tab per group, with a download of all of them.

    Inputs:
        result (dict): From all_scripts.convert_all().

    Returns:
        None.
    """
    language = result.get("language")
    code = indic_fonts.lang_code(language) if language else "und"
    name = langs.label(language) if language in langs.LANGUAGES else "the text"
    count = len(result["results"])
    failed = sum(1 for r in result["results"] if r.get("error"))
    st.success(f"Written in {count - failed} scripts · {name} · rules only, no AI"
               + (f" · {failed} could not be made" if failed else ""), icon=":material/translate:")
    st.html(all_scripts.fonts_css(result["results"]))
    groups = [(key, title, [r for r in result["results"] if r["group"] == key])
              for key, title in all_scripts.GROUPS]
    groups = [g for g in groups if g[2]]
    tabs = st.tabs([f"{title} ({len(items)})" for _, title, items in groups])
    for tab, (_key, _title, items) in zip(tabs, groups):
        with tab:
            st.html('<div class="script-grid">' + "".join(all_scripts.card_html(r, code) for r in items) + "</div>")
            notes = sorted({r["note"] for r in items if r.get("approximate") and r.get("note")})
            if notes:
                with st.expander("≈ What the approximate scripts cannot show", icon=":material/info:"):
                    for note in notes:
                        st.caption(f"• {note}")
    text = all_scripts.as_text(result)
    messages = [{"who": "user", "text": st.session_state.get("anuvada_script_text", ""), "time": "", "qr": [],
                 "secret": False}]
    for item in result["results"]:
        mark = " ≈" if item.get("approximate") else ""
        messages.append({"who": "assistant", "text": f"{item['name']}{mark} – {item['where']}\n"
                                                     f"{item.get('text') or item.get('error', '')}",
                         "time": "", "qr": [], "secret": False})
    chat = chat_export.make_chat(messages, f"{PAGE_NAME} – every script", "Rishi", "rishi")
    left, right = st.columns(2)
    left.download_button("Download every script (PDF)", data=lambda: chat_export.export(chat, "pdf")[0],
                         file_name="every_script.pdf", mime="application/pdf", icon=":material/picture_as_pdf:",
                         key="anuvada_all_download", width="stretch")
    with right.popover("Copy as text", icon=":material/content_copy:", width="stretch"):
        st.code(text, language=None, wrap_lines=True)


def script_tab():
    """
    The Script converter tab: detect a language, write it in one script, or in every script at once
    (rules only, no AI needed).

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    st.text_area("Text", key="anuvada_script_text", height=120, max_chars=20000,
                 placeholder="e.g. a śloka: कर्मण्येवाधिकारस्ते … · नमस्ते भारत · ᱥᱟᱱᱛᱟᱲᱤ · நன்றி · namaste")
    st.button("Try a śloka (Bhagavad Gītā 2.47)", icon=":material/auto_stories:", key="anuvada_sample",
              on_click=use_sample, type="tertiary")
    left, right = st.columns(2)
    left.selectbox("Write it in", [*ltrans.TARGETS, *EXTRA_SCRIPTS], format_func=target_name,
                   key="anuvada_script_to", index=6)
    right.selectbox("Latin text is written in", ["", "iso", "iast", "itrans", "hk"], key="anuvada_script_from",
                    format_func=lambda s: "(leave Latin text as it is)" if not s else ltrans.ROMANISATIONS.get(s, s),
                    help="Only for text typed in Latin letters, e.g. 'namaste' in ITRANS.")
    detect_col, convert_col, all_col = st.columns(3)
    text = ss.get("anuvada_script_text") or ""
    source = ss.get("anuvada_script_from") or None
    detect_clicked = detect_col.button("Detect the language", icon=":material/search:", key="anuvada_detect",
                                       width="stretch")
    convert_clicked = convert_col.button("Convert the script", icon=":material/swap_horiz:", key="anuvada_convert",
                                         width="stretch")
    all_clicked = all_col.button("Every script at once", icon=":material/language:", key="anuvada_convert_all",
                                 type="primary", width="stretch",
                                 help=f"21 Indian languages, old Indian scripts, scripts of other countries and "
                                      f"romanisations ({len(all_scripts.TARGET_INFO)} in all, up to "
                                      f"{all_scripts.MAX_ALL_CHARS:,} characters).")
    try:
        if detect_clicked:
            detect_box(text)
        if convert_clicked:
            convert_one(text, ss.anuvada_script_to, source)
        if all_clicked:
            convert_everything(text, source)
    except ToolboxError as error:
        st.error(str(error))
    if ss.get("anuvada_all_result"):
        st.markdown('<div class="vedic-divider">❖ ❖ ❖</div>', unsafe_allow_html=True)
        show_everything(ss.anuvada_all_result)


def render():
    """
    Draw the अनुवाद page: the Vedic look, the header and the two tabs.

    Inputs:
        None.

    Returns:
        None.
    """
    user = session.refresh_user()
    if not user:
        st.stop()
    dark = apply_vedic_look()
    header(dark)
    tabs = st.tabs(["🪔 Translate", "❓ Ask, one by one", "🔁 Script converter"])
    parts = (lambda: translate_tab(dark), ask_tab, script_tab)
    for tab, part in zip(tabs, parts):
        with tab:
            try:
                part()
            except Exception as error:                  # one broken part must not take the page down
                st.error(f"This part could not be shown: {type(error).__name__}: {error}")
    if st.session_state.get("anuvada_watermark"):
        st.html(vedic_theme.mantra_note_html(dark))


render()
