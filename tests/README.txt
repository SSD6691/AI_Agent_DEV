tests - automatic checks for assistant_5.py and the toolbox
==========================================================

Run everything (no internet or AI model needed, about 5-10 minutes):
    python tests/run_all.py

Run some suites only (names containing the words):
    python tests/run_all.py chain tool

Offline suites (fake AI clients stand in for OpenAI and Ollama):
    test_avatar.py           avatar themes and expressions, role detection, injection safety, PNG
    test_image_reader.py     every image format, EXIF/GPS, SVG, safety limits, vision cache
    test_document_reader.py  PDF, Word, Excel, CSV, PowerPoint, OpenDocument, RTF, EPUB, e-mail,
                             HTML, text/code; path, zip-bomb and binary-file protection
    test_document_search.py  BM25 search, citations, context packing, refresh, summaries
    test_assistant5.py       privacy masking, tool selection, file tools, quick commands
    test_standalone.py       assistant_5 needs no old assistant; results match the archived
                             assistant_4 (imported straight from Archive/old_assistants_*.zip)
    test_tool_learning.py    attacks on both sandbox layers, learning with a fake model, review,
                             saving, tamper detection
    test_learning_chat.py    /learn and /learned inside the chat
    test_ai_provider.py      OpenAI -> Ollama switching, error types, usage, spending guard
    test_chain_chat.py       the provider chain inside the chat
    test_app.py              the Streamlit web app (AppTest): chat without files, roles/avatar,
                             uploads, sources, filter, isolation, password, admin, rate limit
    test_web_engine.py       web-app engine: events, per-visitor state and files (isolation),
                             questions without files, many mixed files, "Ask about" filter

Live tests (tests/live/) use the REAL AI providers from .env - run them one by one:
    python tests/live/live_openai.py        payslip, learning, fallback (OpenAI: a few cents at most)
    python tests/live/live_openai_learn.py  learning only, with OpenAI
    python tests/live/live_learn_only.py    learning with the local model only (slow)
    python tests/live/live_web_app.py       the web app end to end: no files, multi-upload, cross-file, role
They save learned tools to a temporary folder, never to toolbox/learned/.

Tests never use real documents: tests/sample_files.py builds a FICTIONAL payslip in a temporary
folder and points the assistant at it. Your Input_Files folder is never read or changed by tests.
