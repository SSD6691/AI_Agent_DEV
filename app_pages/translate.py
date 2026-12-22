"""
app_pages/translate.py

The Anuvāda (अनुवाद, "translation") page of the web app, in the Vedic look (signed-in users).

What the page shows:
    Header         - the OM-in-a-lotus emblem, ॥ अनुवाद ॥, and a public-domain motto of the day with its
                     meaning; a switch between Prabhāta (dawn) and Sandhyā (dusk).
    Translate tab  - the text (5,000 characters at most); From: "Detect automatically" or any language;
                     To: up to 5 languages (any other language can be typed in, best effort); tone; words to
                     keep; quality check (translated back into English); word meanings. Results appear on
                     palm-leaf cards in the right font and direction, with a romanised line for Indian
                     languages, notes and warnings, and a copy box. ⇄ swaps the languages and moves the
                     translation into the text box. Downloads: text and Word. The last 10 translations of
                     this visit are listed.
    Script converter tab - finds the language of a text, writes a text in another script or romanisation
                     (no AI), and writes a number in the language's own digits and in words.
    Grammar tab    - 22 languages x 5 levels x 60 topics: the general explanation, the language's own rule,
                     examples (with romanised lines), exercises; exact tools for Sanskrit (sandhi, noun and verb
                     forms) and Hindi (noun and verb forms); "Ask the Rishi" (AI tutor).
    Alphabet tab   - the letters of each language with romanisation (and IPA for Devanagari).
    Practice tab   - rounds of 8 exercises, checked without AI, with a score.
    Literature tab - about 210 works of the 22 languages: cards (author, period, summary, awards, copyright
                     status; unconfirmed titles are marked and left without details), the free public-domain
                     text searched with citations (admins download it), "Ask the Rishi about this work" (AI,
                     answers cite the passages), "Translate a passage" and a quiz.

How it works:
    - The translation runs through toolbox/translator.py with this visitor's AI provider chain, so the
      token allowance, usage records and the OpenAI -> Ollama fallback work exactly as in the chat. The
      pieces and target languages are translated in parallel inside the translator.
    - While it works, a diya (oil lamp) flickers (still for visitors who prefer reduced motion).
    - Every text from the AI or the user is HTML-escaped before it is shown.

This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import datetime
import html
import random

import streamlit as st

import assistant_5 as a5
from toolbox import ToolboxError, chat_export, indictrans, literature, role_themes, translator, vedic_theme
from toolbox.literature import texts as literature_texts
from toolbox import languages as langs
from toolbox.languages import detect as ldetect, grammar, numbers as lnumbers, transliterate as ltrans
from toolbox.languages.grammar import alphabet as grammar_alphabet, dravidian_tools, hindi_tools, sanskrit_tools
from toolbox.languages.scripts import SCRIPTS
from webui import indic_fonts, session

MAX_CHARS = 5000
MAX_TARGETS = 5
HISTORY_SIZE = 10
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
    dark = ss.anuvada_time == "dusk"
    try:
        st.html(role_themes.css(vedic_theme.look_for(ss.anuvada_time), font_size=ss.pref_font, mode=ss.pref_look))
        st.html(vedic_theme.page_css(dark))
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
    st.segmented_control("Look", list(vedic_theme.LOOK_LABELS), format_func=vedic_theme.LOOK_LABELS.get,
                         key="anuvada_time", required=True, label_visibility="collapsed")


# ---------------------------------------------------------------------------
# Translation
# ---------------------------------------------------------------------------
def language_keys():
    """
    Every language key, Indian first, then world languages and neighbours.

    Inputs:
        None.

    Returns:
        list[str]: Keys.
    """
    return [row["key"] for row in langs.languages()]


def target_label(value):
    """
    How a target is shown in the "To" list (typed-in languages are shown as typed).

    Inputs:
        value (str): A language key or a typed name.

    Returns:
        str: The label.
    """
    return langs.label(value) if value in langs.LANGUAGES else f"{value} (best effort)"


def run_translation(text, targets, source, tone, keep, quality_check, gloss, engine="auto"):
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

    Returns:
        dict: translator.translate() result.

    Raises:
        ToolboxError: When no AI is configured or the request is invalid.
    """
    ss = st.session_state
    chain = ss.get("chain")
    if chain is None and engine != "indictrans":
        raise ToolboxError("The AI is not configured on this server, so translation is not available.")
    with a5.use_state(ss.engine):
        recorder = a5.STATE.get("recorder")
        if recorder is not None and chain is not None:
            a5.set_chain_context(chain, recorder.chain_context("translate"))
        try:
            result = translator.translate(text, targets, client=chain, source=source, tone=tone, keep=keep,
                                          quality_check=quality_check, gloss=gloss, max_chars=MAX_CHARS,
                                          engine=engine)
        finally:
            if recorder is not None and chain is not None:
                a5.set_chain_context(chain, recorder.chain_context("chat"))
        if recorder is not None:
            names = ",".join(str(t) for t in targets)
            a5.record_safely(recorder.command, f"[Anuvāda] /translate to {names} {text[:500]}",
                             translator.format_result(result)[:4000])
        a5.save_translation(result, text, "web")
    remember_targets(targets)
    return result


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
    st.html('<div class="vedic-divider">॥ ॐ ॥</div>')
    for number, entry in enumerate(result["results"]):
        st.html(indic_fonts.card_html(entry))
        for note in entry["notes"]:
            st.caption(f"ℹ️ {note}")
        if entry.get("quality"):
            quality = entry["quality"]
            st.caption(f"{BADGE_ICONS.get(quality['badge'], '')} Benchmark quality for this language with "
                       f"{quality['engine']}: **{quality['badge']}** (score {quality['score']}) - see LANGUAGES.md")
        if entry["warning"]:
            st.warning(entry["warning"], icon=":material/warning:")
        if entry["errors"]:
            st.error("Some parts could not be translated: " + "; ".join(entry["errors"][:3]))
        if entry["back_translation"]:
            st.caption(f"Back into English: {entry['back_translation']}")
        if entry["gloss"]:
            st.dataframe([{"word": g.get("word", ""), "meaning": g.get("meaning", "")} for g in entry["gloss"][:40]],
                         hide_index=True, key=f"anuvada_gloss_{number}")
        with st.expander("Copy", icon=":material/content_copy:"):
            st.code(entry["text"], language=None, wrap_lines=True)
    st.caption(f"{result['pieces']} part(s) · {result['tokens']:,} tokens · {result['seconds']} s")
    downloads(result)


def downloads(result):
    """
    Download the translation as text or Word.

    Inputs:
        result (dict): translator.translate() result.

    Returns:
        None.
    """
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
    text = translator.format_result(result)
    messages = [{"who": "user", "text": st.session_state.get("anuvada_last_text", ""), "time": "", "qr": [],
                 "secret": False}]
    for entry in result["results"]:
        body = entry["text"] + (f"\n({entry['romanised']})" if entry["romanised"] else "")
        messages.append({"who": "assistant", "text": f"{entry['label']}\n{body}", "time": "", "qr": [],
                         "secret": False})
    chat = chat_export.make_chat(messages, "Anuvāda translation", "Rishi", "rishi")
    left, right = st.columns(2)
    left.download_button("Download text", data=text.encode("utf-8"), file_name=f"anuvada_{stamp}.txt",
                         mime="text/plain", icon=":material/description:", key="anuvada_dl_txt")
    right.download_button("Download Word", data=lambda: chat_export.export(chat, "docx")[0],
                          file_name=f"anuvada_{stamp}.docx", icon=":material/article:", key="anuvada_dl_docx",
                          mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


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
    saved = [t for t in ((ss.get("user") or {}).get("preferred_languages") or []) if t in langs.LANGUAGES]
    ss.setdefault("anuvada_to", saved[:MAX_TARGETS] or ["hindi"])
    ss.setdefault("anuvada_history", [])
    st.text_area("Text to translate", key="anuvada_text", max_chars=MAX_CHARS, height=160,
                 placeholder="Type or paste text in any language – it is detected automatically.")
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
        text, targets = (ss.get("anuvada_text") or "").strip(), list(ss.get("anuvada_to") or [])
        if not text:
            st.warning("Type the text to translate first.")
        elif not targets:
            st.warning("Choose at least one language under To.")
        else:
            done = False
            waiting = st.empty()
            waiting.html(f'<div class="diya-wait">{vedic_theme.diya_svg(44)} <span>Translating into '
                         f'{len(targets)} language(s)…</span></div>')
            try:
                keep = [w.strip() for w in (ss.get("anuvada_keep") or "").split(",") if w.strip()]
                result = run_translation(text, targets, ss.get("anuvada_from", "auto"),
                                         ss.get("anuvada_tone") or "neutral", keep, bool(ss.get("anuvada_check")),
                                         bool(ss.get("anuvada_gloss")), ss.get("anuvada_engine") or "auto")
                ss.anuvada_result, ss.anuvada_last_text = result, text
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


# ---------------------------------------------------------------------------
# Script converter
# ---------------------------------------------------------------------------
def target_name(target):
    """
    A readable name for a transliteration target.

    Inputs:
        target (str): A transliterate.TARGETS key.

    Returns:
        str: E.g. "Tamil", "Ol Chiki", "IAST".
    """
    return ltrans.ROMANISATIONS.get(target) or SCRIPTS.get(target, {}).get("name", target)


def script_tab():
    """
    The Script converter tab: detect a language, change the script, numbers in words (no AI needed).

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    st.text_area("Text", key="anuvada_script_text", height=120, max_chars=20000,
                 placeholder="e.g. नमस्ते भारत · ᱥᱟᱱᱛᱟᱲᱤ · میں بھارت میں ہوں · namaste")
    left, right = st.columns(2)
    left.selectbox("Write it in", ltrans.TARGETS, format_func=target_name, key="anuvada_script_to", index=6)
    right.selectbox("Latin text is written in", ["", "iso", "iast", "itrans", "hk"], key="anuvada_script_from",
                    format_func=lambda s: "(leave Latin text as it is)" if not s else ltrans.ROMANISATIONS.get(s, s),
                    help="Only for text typed in Latin letters, e.g. 'namaste' in ITRANS.")
    detect_col, convert_col = st.columns(2)
    text = ss.get("anuvada_script_text") or ""
    if detect_col.button("Detect the language", icon=":material/search:", key="anuvada_detect"):
        found = ldetect.detect(text)
        if not found["language"]:
            st.info("No language found – the text has no letters, or its script is not supported.")
        else:
            sure = "sure" if found["certain"] else "not sure – a longer text helps"
            script = SCRIPTS.get(found["script"], {}).get("name", found["script"])
            st.success(f"{langs.label(found['language'])} · {script} script · "
                       f"{int(found['confidence'] * 100)}% ({sure})")
            for part in found["mixed"]:
                st.caption(f"Also contains {part['name']} ({int(part['share'] * 100)}% of the letters)")
    if convert_col.button("Convert the script", icon=":material/swap_horiz:", key="anuvada_convert"):
        try:
            result = ltrans.transliterate(text, ss.anuvada_script_to, source=ss.get("anuvada_script_from") or None)
            if not result["converted"]:
                st.info("Nothing to convert. For Latin letters, say which romanisation they use.")
            else:
                st.html(f'<div class="palm-card"><h4>{target_name(result["target"])}</h4>'
                        f'{indic_fonts.text_html(result["text"], result["target"])}</div>')
                for note in result["notes"]:
                    st.caption(f"ℹ️ {note}")
                with st.expander("Copy", icon=":material/content_copy:"):
                    st.code(result["text"], language=None, wrap_lines=True)
        except ToolboxError as error:
            st.error(str(error))
    st.divider()
    st.markdown("##### Numbers")
    number_col, language_col = st.columns(2)
    number_col.text_input("Number", key="anuvada_number", placeholder="e.g. 1234567")
    language_col.selectbox("Language", [row["key"] for row in langs.languages("indian")] + ["english", "arabic"],
                           format_func=langs.label, key="anuvada_number_lang", index=5)
    if ss.get("anuvada_number"):
        try:
            grouped = lnumbers.group_indian(ss.anuvada_number)
            native = lnumbers.to_native_digits(grouped, ss.anuvada_number_lang)
            st.html(f'<div class="palm-card"><h4>{grouped}</h4>'
                    f'{indic_fonts.text_html(native, ss.anuvada_number_lang)}</div>')
            try:
                st.markdown(f"**In words:** {lnumbers.number_to_words(ss.anuvada_number, ss.anuvada_number_lang)}")
            except ToolboxError:
                st.caption("Numbers in words are available in English, Hindi, Tamil and Telugu so far.")
        except ToolboxError as error:
            st.error(str(error))


# ---------------------------------------------------------------------------
# Grammar, alphabet and practice (toolbox/languages/grammar)
# ---------------------------------------------------------------------------
def indian_keys():
    """
    The 22 Indian language keys, alphabetical by English name.

    Inputs:
        None.

    Returns:
        list[str]: Keys.
    """
    return [row["key"] for row in langs.languages("indian")]


def coverage_note(language):
    """
    One line about how far a language's grammar pack is written.

    Inputs:
        language (str): A language key.

    Returns:
        str: E.g. "60 of 60 topics written · 134 examples".
    """
    row = next((r for r in grammar.coverage() if r["language"] == language), None)
    if not row or not row["covered"]:
        return "Only the general explanations so far - this language's own pack is coming."
    review = "" if row["review"] == "standard" else " · needs native-speaker review"
    return f"{row['covered']} of {row['total']} topics written · {row['examples']} examples{review}"


def run_tutor(language, topic_id, question, sentence):
    """
    Ask the Rishi tutor with this visitor's AI chain (tokens recorded as "tutor").

    Inputs:
        language (str):        A language key.
        topic_id (str):        The topic.
        question (str | None): The learner's question.
        sentence (str | None): A sentence to check.

    Returns:
        str: The answer.

    Raises:
        ToolboxError: When no AI is configured.
    """
    ss = st.session_state
    chain = ss.get("chain")
    if chain is None:
        raise ToolboxError("The AI is not configured on this server, so the Rishi tutor is not available.")
    with a5.use_state(ss.engine):
        recorder = a5.STATE.get("recorder")
        if recorder is not None:
            a5.set_chain_context(chain, recorder.chain_context("tutor"))
        try:
            return grammar.ask_tutor(chain, language, topic_id, question, sentence)
        finally:
            if recorder is not None:
                a5.set_chain_context(chain, recorder.chain_context("chat"))


def forms_tools(language):
    """
    The exact grammar tools for Sanskrit (sandhi, noun forms, verb forms), Hindi (noun and verb forms) and Tamil
    (case forms, verb forms).

    Inputs:
        language (str): The language key.

    Returns:
        None.
    """
    if language not in ("sanskrit", "hindi", "tamil"):
        return
    with st.expander("🔧 Exact forms (no AI)", expanded=False):
        if language == "sanskrit":
            sandhi_col, noun_col, verb_col = st.tabs(["Sandhi", "Noun forms", "Verb forms"])
            with sandhi_col:
                left, right = st.columns(2)
                first = left.text_input("First word", key="gr_sandhi_a", placeholder="देव / deva")
                second = right.text_input("Second word", key="gr_sandhi_b", placeholder="इन्द्र / indra")
                separate = st.checkbox("Separate words (रामो गच्छति)", key="gr_sandhi_words")
                if first and second:
                    try:
                        result = sanskrit_tools.sandhi(first, second, compound=not separate)
                        st.html(f'<div class="palm-card">{indic_fonts.text_html(result["devanagari"], "sanskrit")}'
                                f'<div class="roman">{html.escape(result["iast"])}</div>'
                                f'<div class="engine">{html.escape(result["rule"])}</div></div>')
                    except ToolboxError as error:
                        st.error(str(error))
            with noun_col:
                left, right = st.columns([3, 1])
                word = left.text_input("Stem", key="gr_decline_word", placeholder="राम / rāma / nadī / pitṛ")
                gender = right.selectbox("Gender", ["", "m", "f", "n"], key="gr_decline_gender",
                                         format_func=lambda g: {"": "usual", "m": "masc.", "f": "fem.", "n": "neut."}[g])
                if word:
                    try:
                        table = sanskrit_tools.decline(word, gender or None)
                        st.caption(f"{table['stem']} - {table['label']}")
                        st.dataframe([{"case": f"{r['case']} ({r['english']})",
                                       "singular": f"{r['forms'][0]['devanagari']} · {r['forms'][0]['iast']}",
                                       "dual": f"{r['forms'][1]['devanagari']} · {r['forms'][1]['iast']}",
                                       "plural": f"{r['forms'][2]['devanagari']} · {r['forms'][2]['iast']}"}
                                      for r in table["cases"]], hide_index=True, key="gr_decline_table")
                    except ToolboxError as error:
                        st.error(str(error))
            with verb_col:
                left, right = st.columns([2, 2])
                root = left.selectbox("Root", ["as"] + list(sanskrit_tools.ROOTS), key="gr_root",
                                      format_func=lambda r: "as (to be)" if r == "as" else
                                      f"{r} ({sanskrit_tools.ROOTS[r]['meaning']})")
                lakara = right.selectbox("Tense / mood", list(sanskrit_tools.LAKARAS), key="gr_lakara",
                                         format_func=lambda k: f"{k} - {sanskrit_tools.LAKARAS[k]}")
                result = sanskrit_tools.conjugate(root, lakara)
                st.caption(f"√{result['root']} - class {result['class']}, {result['pada']}")
                st.dataframe([{"person": row["english"],
                               **{n: f"{f['devanagari']} · {f['iast']}" for n, f in zip(("singular", "dual", "plural"),
                                                                                       row["forms"])}}
                              for row in result["tables"][lakara]["rows"]], hide_index=True, key="gr_verb_table")
        elif language == "tamil":
            noun_col, verb_col = st.tabs(["Case forms", "Verb forms"])
            with noun_col:
                noun = st.text_input("Noun", key="gr_ta_noun", placeholder="மரம் / வீடு / அம்மா / பால்")
                if noun:
                    try:
                        table = dravidian_tools.tamil_cases(noun)
                        st.caption(table["pattern"])
                        st.dataframe([{"case": r["case"], "form": r["form"], "Tamil name": r["tamil_name"]}
                                      for r in table["forms"]], hide_index=True, key="gr_ta_noun_table")
                        st.caption(f"ℹ️ {table['note']}")
                    except ToolboxError as error:
                        st.error(str(error))
            with verb_col:
                verb = st.selectbox("Verb", list(dravidian_tools.TAMIL_VERBS), key="gr_ta_verb",
                                    format_func=lambda v: f"{v} ({dravidian_tools.TAMIL_VERBS[v]['meaning']})")
                result = dravidian_tools.tamil_verb(verb)
                st.dataframe([{"pronoun": p["pronoun"], **{t: result["tenses"][t][i]["form"] for t in result["tenses"]}}
                              for i, p in enumerate(result["tenses"]["present"])], hide_index=True, key="gr_ta_verb_table")
        else:
            noun_col, verb_col = st.tabs(["Noun forms", "Verb forms"])
            with noun_col:
                left, right = st.columns([3, 1])
                noun = left.text_input("Noun", key="gr_hi_noun", placeholder="लड़का / किताब / लड़की")
                gender = right.selectbox("Gender", ["", "m", "f"], key="gr_hi_gender",
                                         format_func=lambda g: {"": "guess", "m": "masc.", "f": "fem."}[g])
                if noun:
                    try:
                        table = hindi_tools.decline(noun, gender or None)
                        st.dataframe([{"": "singular", "direct": table["singular_direct"],
                                       "oblique": table["singular_oblique"]},
                                      {"": "plural", "direct": table["plural_direct"], "oblique": table["plural_oblique"]}],
                                     hide_index=True, key="gr_hi_noun_table")
                        if table["guessed"]:
                            st.caption("The gender was guessed from the ending - choose it if it is wrong.")
                    except ToolboxError as error:
                        st.error(str(error))
            with verb_col:
                verb = st.text_input("Verb", key="gr_hi_verb", placeholder="करना / पढ़ना / जाना")
                if verb:
                    try:
                        result = hindi_tools.conjugate(verb)
                        tense = st.selectbox("Tense", list(result["tenses"]), key="gr_hi_tense",
                                             format_func=lambda t: result["tenses"][t]["name"])
                        st.dataframe([{"pronoun": r["pronoun"], "masculine": r["masculine"], "feminine": r["feminine"]}
                                      for r in result["tenses"][tense]["rows"]], hide_index=True, key="gr_hi_verb_table")
                        for note in result["notes"]:
                            st.caption(f"ℹ️ {note}")
                    except ToolboxError as error:
                        st.error(str(error))


def grammar_tab():
    """
    The Grammar tab: language, level, topic; the explanation, the language's rule, examples, exercises, the
    exact tools and "Ask the Rishi".

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    keys = indian_keys()
    left, right = st.columns(2)
    language = left.selectbox("Language", keys, format_func=langs.label, key="gr_lang", index=keys.index("hindi"))
    right.caption(coverage_note(language))
    level = st.segmented_control("Level", grammar.LEVEL_KEYS, key="gr_level", default="primary", required=True,
                                 format_func=lambda k: next(r["name"] for r in grammar.LEVELS if r["key"] == k))
    items = grammar.topics(language, level or "primary")
    titles = {item["id"]: ("✓ " if item["covered"] else "· ") + item["title"] for item in items}
    topic_id = st.selectbox("Topic", list(titles), format_func=titles.get, key="gr_topic")
    entry = grammar.topic(language, topic_id)
    st.markdown(f"#### {entry['title']} · *{entry['term']}*")
    st.caption(entry["level_name"])
    st.markdown(entry["about"])
    if entry["rule"]:
        st.html(f'<div class="palm-card"><h4>{html.escape(langs.label(language))}</h4>'
                f'<div>{html.escape(entry["rule"])}</div></div>')
    else:
        st.info("This language's own rule for this topic is not written yet - the explanation above is general. "
                "Ask the Rishi for examples.", icon=":material/info:")
    for example in entry["examples"]:
        st.html(f'<div class="palm-card">{indic_fonts.text_html(example["native"], language)}'
                + (f'<div class="roman">{html.escape(example["roman"])}</div>' if example["roman"] else "")
                + f'<div class="engine">{html.escape(example["english"])}</div></div>')
    if entry["exercises"]:
        with st.expander(f"Try it ({len(entry['exercises'])})", icon=":material/edit_note:"):
            for number, exercise in enumerate(entry["exercises"]):
                st.markdown(f"**{number + 1}.** {exercise['question']}")
                st.caption(f"Answer: {exercise['answer'].split('|')[0].strip()}")
    if entry["review"] != "standard":
        st.caption("ℹ️ This language's grammar pack still needs native-speaker review.")
    forms_tools(language)
    with st.expander("🧘 Ask the Rishi (AI tutor)", icon=":material/school:"):
        question = st.text_input("Your question (optional)", key="gr_question",
                                 placeholder="e.g. When do I use ने?")
        sentence = st.text_input("Or a sentence to check (optional)", key="gr_sentence")
        if st.button("Ask the Rishi", key="gr_ask", icon=":material/psychology:"):
            waiting = st.empty()
            waiting.html(f'<div class="diya-wait">{vedic_theme.diya_svg(36)} <span>The Rishi is thinking…</span></div>')
            try:
                ss.gr_answer = run_tutor(language, topic_id, question.strip() or None, sentence.strip() or None)
            except ToolboxError as error:
                st.error(str(error))
            except Exception as error:                  # an AI problem must not break the page
                st.error(f"The tutor could not answer: {type(error).__name__}: {str(error)[:200]}")
            finally:
                waiting.empty()
        if ss.get("gr_answer"):
            st.markdown(ss.gr_answer)


def alphabet_tab():
    """
    The Alphabet tab: the letters of a language with romanisation (and IPA for Devanagari).

    Inputs:
        None.

    Returns:
        None.
    """
    keys = indian_keys()
    language = st.selectbox("Language", keys, format_func=langs.label, key="al_lang", index=keys.index("hindi"))
    try:
        chart = grammar_alphabet.alphabet(language)
    except ToolboxError as error:
        st.error(str(error))
        return
    for group in chart["groups"]:
        st.markdown(f"##### {group['name']}" + (f" · *{group['note']}*" if group["note"] else ""))
        cells = "".join(
            f'<div class="letter-cell">{indic_fonts.text_html(l["letter"], language, "letter")}'
            f'<div class="roman">{html.escape(l["roman"])}</div>'
            + (f'<div class="ipa">[{html.escape(l["ipa"])}]</div>' if l["ipa"] else "") + "</div>"
            for l in group["letters"])
        st.html(f'<div class="letter-grid">{cells}</div>')


def practice_tab():
    """
    The Practice tab: a round of up to 8 exercises, checked without AI, with a score.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    keys = indian_keys()
    left, right = st.columns(2)
    language = left.selectbox("Language", keys, format_func=langs.label, key="pr_lang", index=keys.index("hindi"))
    level = right.selectbox("Level", ["all"] + grammar.LEVEL_KEYS, key="pr_level",
                            format_func=lambda k: "All levels" if k == "all" else
                            next(r["name"] for r in grammar.LEVELS if r["key"] == k))
    pool = grammar.practice(language, None if level == "all" else level)
    if not pool:
        st.info("No exercises for this language and level yet.")
        return
    signature = f"{language}|{level}"
    if ss.get("pr_signature") != signature or st.button("New round", icon=":material/refresh:", key="pr_new"):
        ss.pr_signature = signature
        ss.pr_items = random.sample(pool, min(8, len(pool)))
        ss.pr_round = ss.get("pr_round", 0) + 1
        ss.pr_checked = False
    for number, item in enumerate(ss.pr_items):
        st.markdown(f"**{number + 1}.** {item['question']}  \n*{item['title']}*")
        st.text_input("Your answer", key=f"pr_answer_{ss.pr_round}_{number}", label_visibility="collapsed")
    if st.button("Check my answers", type="primary", icon=":material/task_alt:", key="pr_check"):
        ss.pr_checked = True
    if ss.get("pr_checked"):
        score = 0
        for number, item in enumerate(ss.pr_items):
            given = ss.get(f"pr_answer_{ss.pr_round}_{number}", "")
            right_answer = grammar.check_answer(given, item["answer"])
            score += right_answer
            if not right_answer:
                st.caption(f"{number + 1}. ✗ expected: {item['answer'].split('|')[0].strip()}")
        st.success(f"Score: {score} / {len(ss.pr_items)}")


# ---------------------------------------------------------------------------
# Literature
# ---------------------------------------------------------------------------
KIND_ICONS = {"epic": "🏹", "scripture": "🕉️", "devotional": "🪔", "poetry": "🪶", "novel": "📖", "story": "📜",
              "drama": "🎭", "chronicle": "🏛️", "treatise": "📐", "grammar": "🔤", "folk": "🌾", "autobiography": "✍️",
              "humour": "😄", "magazine": "🗞️"}


def card_html(view):
    """
    A work's catalogue card as a palm-leaf card (every text escaped; the native title in its own font).

    Inputs:
        view (dict): literature.card_view() result.

    Returns:
        str: HTML.
    """
    esc = html.escape
    title = esc(view["roman"]) + (f' · <span class="engine">{esc(view["english"])}</span>' if view["english"] else "")
    native = indic_fonts.text_html(view["native"], view["language"]) if view["native"] else ""
    facts = " · ".join(esc(x) for x in (view["author"] or "", view["year"], view["kind"]) if x)
    parts = [f'<div class="palm-card"><h4>{KIND_ICONS.get(view["kind"], "📚")} {title}</h4>', native,
             f'<div class="roman">{facts}</div>' if facts else ""]
    if not view["verified"]:
        parts.append('<div class="engine">⚠ Unverified title - no details are given rather than guessed.</div>')
    if view["summary"]:
        parts.append(f"<div>{esc(view['summary'])}</div>")
    if view["themes"]:
        parts.append(f'<div class="engine">Themes: {esc(", ".join(view["themes"]))}</div>')
    if view["awards"]:
        parts.append(f'<div class="engine">🏆 {esc(", ".join(view["awards"]))}</div>')
    if view["note"]:
        parts.append(f'<div class="engine">Note: {esc(view["note"])}</div>')
    parts.append(f'<div class="engine">© {esc(view["copyright"]["label"])}</div></div>')
    return "".join(parts)


def run_ask_book(card, question):
    """
    Ask the Rishi about a work with this visitor's AI chain (tokens recorded as "literature").

    Inputs:
        card (dict):    The work's card.
        question (str): The question.

    Returns:
        dict: literature.ask_about_work() result.

    Raises:
        ToolboxError: When no AI is configured or the question is invalid.
    """
    ss = st.session_state
    chain = ss.get("chain")
    if chain is None:
        raise ToolboxError("The AI is not configured on this server, so the Rishi cannot answer.")
    with a5.use_state(ss.engine):
        recorder = a5.STATE.get("recorder")
        if recorder is not None:
            a5.set_chain_context(chain, recorder.chain_context("literature"))
        try:
            result = literature.ask_about_work(chain, card, question)
        finally:
            if recorder is not None:
                a5.set_chain_context(chain, recorder.chain_context("chat"))
        a5.save_literature_query(result, question)
        if recorder is not None:
            a5.record_safely(recorder.command, f"[Anuvāda] /ask-book {card['roman']} :: {question[:500]}",
                             result["answer"][:4000])
    return result


def free_text_tools(view):
    """
    The free text of a work: download it (admins), search it with citations.

    Inputs:
        view (dict): literature.card_view() result.

    Returns:
        None.
    """
    ss = st.session_state
    if not view["free_texts"]:
        st.caption("No free text: the work is not in the public domain, or no public-domain edition is offered.")
        return
    missing = [t for t in view["free_texts"] if not t["present"]]
    for text in view["free_texts"]:
        st.caption(f"📜 {text['title']} - {text.get('creator', '')} · "
                   + ("downloaded" if text["present"] else "not downloaded yet")
                   + (f" · [source]({text['page']})" if text.get("page") else ""))
    if missing:
        if ss.get("admin"):
            if st.button("Download the free text", key="lit_download", icon=":material/download:"):
                with st.spinner("Downloading from Project Gutenberg…"):
                    results = literature_texts.download_texts([t["id"] for t in missing])
                failed = [r for r in results if r["status"] == "error"]
                if failed:
                    st.error("; ".join(f"{r['id']}: {r['error']}" for r in failed))
                else:
                    st.success("Downloaded.")
        else:
            st.caption("An admin can download it (Admin → Literature).")
        if len(missing) == len(view["free_texts"]):
            return
    query = st.text_input("Search the text", key="lit_query", placeholder="e.g. duty without attachment")
    if query.strip():
        with st.spinner("Searching (the first search builds the index)…"):
            hits = literature_texts.search_texts(query, work=view["id"], top_k=5)
        if not hits:
            st.info("No passage matched.")
        for hit in hits:
            st.html(f'<div class="palm-card"><div class="roman">{html.escape(hit["citation"])}</div>'
                    f'<div>{html.escape(hit["text"][:1200])}</div></div>')


def literature_tab():
    """
    The Literature tab: works by language, a work's card, its free text with citations, "Ask the Rishi about
    this work", "Translate a passage" and a quiz.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    keys = [row["language"] for row in literature.summary()]
    counts = {row["language"]: row for row in literature.summary()}
    left, right = st.columns(2)
    language = left.selectbox("Language", keys, format_func=langs.label, key="lit_lang", index=keys.index("sanskrit"))
    row = counts[language]
    right.caption(f"{row['works']} works · {row['verified']} verified · "
                  f"{row['free_texts']} free text(s) · ? = title not confirmed")
    cards = literature.works(language)
    ids = [c["id"] for c in cards]
    names = {c["id"]: ("" if c["verified"] else "? ") + c["roman"] + (f" - {c['author']}" if c["author"] else "")
             for c in cards}
    work_id = st.selectbox("Work", ids, format_func=names.get, key="lit_work")
    view = literature.card_view(next(c for c in cards if c["id"] == work_id))
    st.html(card_html(view))
    st.caption("Grammar topics for reading it: " + ", ".join(
        grammar.TOPICS[t]["title"] for t in view["grammar_topics"] if t in grammar.TOPICS))
    free_text_tools(view)
    with st.expander("🧘 Ask the Rishi about this work", icon=":material/school:"):
        question = st.text_input("Your question", key="lit_question",
                                 placeholder="e.g. What is the main conflict? Quote a passage.")
        if st.button("Ask the Rishi", key="lit_ask", icon=":material/psychology:", disabled=not question.strip()):
            waiting = st.empty()
            waiting.html(f'<div class="diya-wait">{vedic_theme.diya_svg(36)} <span>The Rishi is reading…</span></div>')
            try:
                ss.lit_answer = run_ask_book(view, question.strip())
            except ToolboxError as error:
                st.error(str(error))
            except Exception as error:                  # an AI problem must not break the page
                st.error(f"The Rishi could not answer: {type(error).__name__}: {str(error)[:200]}")
            finally:
                waiting.empty()
        answer = ss.get("lit_answer")
        if answer and answer["work"]["id"] == view["id"]:
            st.markdown(answer["answer"])
            for number, citation in enumerate(answer["citations"], 1):
                st.caption(f"[{number}] {citation}")
    with st.expander("🔁 Translate a passage", icon=":material/translate:"):
        passage = st.text_area("Passage", key="lit_passage", max_chars=MAX_CHARS, height=120)
        target = st.selectbox("Into", language_keys(), format_func=langs.label, key="lit_target")
        if st.button("Translate", key="lit_translate", icon=":material/translate:", disabled=not passage.strip()):
            try:
                with st.spinner("Translating…"):
                    ss.lit_translation = run_translation(passage, [target], "auto", "neutral", [], False, False)
            except ToolboxError as error:
                st.error(str(error))
            except Exception as error:                  # an AI problem must not break the page
                st.error(f"The translation failed: {type(error).__name__}: {str(error)[:200]}")
        result = ss.get("lit_translation")
        if result:
            for entry in result["results"]:
                st.html(indic_fonts.card_html(entry))
                if entry["warning"]:
                    st.warning(entry["warning"], icon=":material/warning:")
    with st.expander("🎯 Literature quiz", icon=":material/quiz:"):
        if st.button("New quiz", key="lit_quiz_new", icon=":material/refresh:") or ss.get("lit_quiz_lang") != language:
            ss.lit_quiz_lang = language
            ss.lit_quiz_round = ss.get("lit_quiz_round", 0) + 1
            try:
                ss.lit_quiz = literature.quiz(language, 5)
            except ToolboxError:
                ss.lit_quiz = literature.quiz(None, 5)
        score = 0
        for number, item in enumerate(ss.lit_quiz):
            choice = st.radio(f"{number + 1}. {item['question']}", item["options"], index=None,
                              key=f"lit_quiz_{ss.lit_quiz_round}_{number}")
            if choice is not None:
                right_answer = choice == item["answer"]
                score += right_answer
                st.caption("✓ right" if right_answer else f"✗ it is {item['answer']}")
        answered = sum(ss.get(f"lit_quiz_{ss.lit_quiz_round}_{n}") is not None for n in range(len(ss.lit_quiz)))
        if answered:
            st.success(f"Score: {score} / {answered}")


def render():
    """
    Draw the Anuvāda page.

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
    tabs = st.tabs(["🪔 Translate", "📜 Grammar", "🔤 Alphabet", "🎯 Practice", "📚 Literature", "🔁 Script converter"])
    parts = (lambda: translate_tab(dark), grammar_tab, alphabet_tab, practice_tab, literature_tab, script_tab)
    for tab, part in zip(tabs, parts):
        with tab:
            try:
                part()
            except Exception as error:                  # one broken part must not take the page down
                st.error(f"This part could not be shown: {type(error).__name__}: {error}")


render()
