# विद्यावर्धिनी सखा (Assistant 5): an AI agent with tools, files, roles and a face

**विद्यावर्धिनी सखा** (*Vidyāvardhinī Sakhā*, "the friend who grows knowledge" – the project started as
"Assistant 5", and the files keep that name) is a production-style AI agent written in Python. You can use it in a **terminal**
(`assistant_5.py`) or as a **web app** (`app.py`, built with Streamlit) that other people can use.

It answers questions with **real tools first**: a calculator, a maths library of 537 operations, 268 physics, 126 chemistry and 139 computer-science calculators,
a world clock, password and QR-code generators, dice, and tools it has **learned**. The AI model
explains the results instead of guessing. It can also **read the files you give it** (PDF, Word,
Excel, PowerPoint, images and about 180 other formats) and answer questions about them, with sources.
Files are **optional**: you can simply ask a question.

The assistant takes on any **role** you give it (teacher, pirate, chef…), including **20 DC and
Marvel superheroes** (Batman, Wonder Woman, Spider-Man, Iron Man …), and its **illustrated avatar**
changes to match. In the web app the avatar's expression shows what the agent is doing (thinking,
reading, calculating, learning), and the **whole page** – colours, background pattern, fonts, emblem,
logo and tab icon – follows the role too. Any chat can be **downloaded** as Word, PDF, Excel,
PowerPoint, a web page, Markdown, text, CSV, JSON or PNG/JPEG pictures.

The web app is ready to be **shared**: people **sign in with their own e-mail account** (password,
e-mailed one-time code, or Google), **everything is stored in a database** – conversations, tool calls,
uploaded files and the **input / output / total tokens** of every AI call – and each account has a
**token allowance**; when it runs out the user asks for more and an **admin approves** it. One command
(`python share_app.py`) gives you a public link, and notebooks run the app on **Google Colab** and
**Databricks**.

| | |
|---|---|
| 🧠 **AI** | OpenAI first (`gpt-6-luna` by default – the cheapest model, 8/8 in the benchmark), with a local **Ollama** model as an automatic fallback |
| 🎛️ **Model choice** | Pick any of 20 OpenAI and 21 Ollama models (web sidebar or `/model`) – plus **Claude, Gemini, Groq and OpenRouter** as soon as their API key is added (placeholders until then; free tiers for Gemini, Groq and OpenRouter); official prices, GPU fit, recommendations; local models are **downloaded automatically** ([Appendix B](#12-appendix-b-choosing-an-ai-model)) |
| 🧮 **Tools** | 24 AI tools in 6 groups + 25 quick commands; the AI is told to *always* use a tool for facts |
| 📁 **Files** | 14 kinds of document + 96 image formats, BM25 search with citations ("payslip.pdf, page 1") |
| 🖼️ **Images** | Facts/EXIF/GPS, text via OCR (Tesseract), descriptions via a local vision model |
| 🎓 **Learning** | When no tool fits, the AI can write a new one: safety-checked, sandbox-tested, saved only after you approve |
| 🎭 **Roles & avatar** | 26 drawn avatar themes × 7 expressions, made locally as SVG (incl. a Rishi – a Vedic sage); 31 ready-made roles incl. 20 superheroes |
| 🦸 **Superhero looks** | Each hero gets its own page: colours, original background pattern, Google fonts, emblem, logo, tab icon, motto, corner style, avatar colours (tone only – tools and facts unchanged) |
| ⬇️ **Downloads** | the web app downloads **PDF only** (chat, saved conversations, translations, every-script cards, QR codes), every script printed correctly; the terminal keeps 11 formats (DOCX, PDF, XLSX, PPTX, HTML, MD, TXT, CSV, JSON, PNG, JPEG); generated passwords and PINs left out by default |
| 👤 **Accounts** | Sign up with e-mail (confirmed by code), password or one-time code (OTP) sign-in, forgot password, Google sign-in, admins |
| 🗄️ **Database** | SQLite locally or Postgres (`DATABASE_URL`): users, conversations, messages, tool calls, files, token usage, audit log |
| 🎟️ **Token allowance** | Per-account allowance (default 100,000), checked before every AI call; renewal requests approved by admins, e-mail notifications |
| ⚡ **Parallel** | Many visitors answered at once, parallel tool calls, files parsed in parallel processes, parallel OCR and dashboards |
| ➗ **Readable maths** | LaTeX drawn properly on the web (`$$ M = \frac{275625}{525} $$`), plain Unicode in the terminal (`M = 275625/525 = 525`) |
| 🎨 **Role looks** | 26 page looks (+ 20 hero looks and a Vedic dusk look) (colours, background, fonts) that follow the role, text-size control, all checked for WCAG contrast |
| 🔗 **Sharing** | Public link (`share_app.py`), Streamlit Cloud + Neon, Google Colab, Databricks notebook and Databricks Apps ([Appendix A](#11-appendix-a-sharing-the-app-step-by-step)) |
| 🔒 **Privacy & safety** | ID numbers masked before cloud AI, file text treated as data, two-layer code sandbox, hashed passwords and codes, generated secrets never stored, a chemistry safety guardrail that refuses weapons, drugs and harm before any AI model is asked |
| 📜 **Grammar** | 22 Indian languages × 5 levels (primary school to university) × 60 topics; a pack for every language (full Hindi and Sanskrit packs); exact Sanskrit sandhi, noun and verb forms, Hindi verb and noun tables and Tamil case and verb forms; alphabet charts for all 22; practice rounds; the Rishi AI tutor |
| 🌏 **Languages & translation** | The **अनुवाद** page (its name is shown in Devanagari only) in a Vedic look (dawn and dusk, palm-leaf cards, ॐ-in-lotus emblem, a toran garland, a faint **Vedic mantra watermark** – the Gāyatrī mantra at dawn, the Śānti mantra at dusk) with three tabs, **Translate**, **Ask, one by one** (many requests answered with steps: rules → IndicTrans2 → Ollama → OpenAI) and **Script converter**, for 21 Indian languages (Urdu is not offered there; the chat still translates it). In the chat and the terminal: **translate** between all 22 Indian languages of the Eighth Schedule, English, Russian, Chinese, Japanese, French and 23 more (any other language by name, best effort) – several languages at once, in parallel, with romanised lines and an optional quality check; automatic detection of the language of any text, conversion between scripts (Devanagari ↔ Tamil ↔ Ol Chiki ↔ Meetei Mayek ↔ Urdu ↔ IAST …) and a śloka in 43 scripts at once (Brahmi, Thai, Khmer, Greek, Hebrew, katakana, hangul …), native digits, numbers in words (lakh/crore), Noto fonts for every script |
| 📚 **Literature** *(chat and terminal)* | About 210 works of the 22 languages: cards with author, period, summary, awards and copyright status (unconfirmed titles marked, nothing invented); public-domain texts (Gita, Ramayana, Mahabharata, Gitanjali, Shakuntala …) searched with citations; *Ask the Rishi about this work*; a quiz |
| 🎓 **Study roadmap** *(being built)* | Math, physics, chemistry and computer science from primary school to PhD ([ROADMAP.md](ROADMAP.md)): topics, free resources with live-checked links (plus 🌐 resources from the open internet), textbooks, checkpoints, prerequisites, an AI-agent shortcut; `/roadmap` and a chat tool |
| 🧰 **Tool pages** | Their own pages in the top bar: **🧮 Calculator** (**ask questions** – typed, pasted or uploaded, one or many, mixed subjects – answered one by one with LaTeX steps: the toolbox first, then Ollama, then OpenAI; and all 1,070 maths, physics, chemistry and computer-science calculators, primary school → PhD, each with a ready-filled form built from the calculator itself; no AI), **🔐 Strong password** (passwords, passphrases, PINs, strength check), **🎲 Roll dice** and **🕰️ World clock** (cities and a time-zone converter); the left panel (persona, files, AI model, settings) is on every page |
| 📏 **Rules-first translation** | Every translation is worked out by rules first, the same way every time: clean-up (Unicode, invisible characters, dandas), a phrase book of famous verses and phrases (also recognised when typed with letters wrong or missing, with the differences shown), approved translations, Sanskrit **sandhi-viccheda** with the grammar and dictionary meaning of every word (vidyut + Monier-Williams), dictionary meanings for single words. Only what the rules cannot answer goes to IndicTrans2 or the AI – with what the rules found as a reference – and the AI's answers are kept, so the same text always gives the same translation |
| ✅ **Tested** | 55 automated test suites (no network needed) on Python 3.15, plus live tests and a model benchmark |

---

## Contents

1. [Quick start](#1-quick-start)
2. [Using the assistant](#2-using-the-assistant)
3. [Architecture](#3-architecture)
   - [3.1 System overview](#31-system-overview)
   - [3.2 Project structure](#32-project-structure)
   - [3.3 A message's journey](#33-a-messages-journey)
   - [3.4 Choosing tools – files are optional](#34-choosing-tools--files-are-optional)
   - [3.5 Reading many files and finding the answer](#35-reading-many-files-and-finding-the-answer)
   - [3.6 Understanding images](#36-understanding-images)
   - [3.7 AI providers and automatic fallback](#37-ai-providers-and-automatic-fallback)
   - [3.8 Learning new tools](#38-learning-new-tools)
   - [3.9 The two-layer sandbox](#39-the-two-layer-sandbox)
   - [3.10 Privacy masking](#310-privacy-masking)
   - [3.11 The web app: many visitors, kept apart](#311-the-web-app-many-visitors-kept-apart)
   - [3.12 The avatar engine](#312-the-avatar-engine)
   - [3.13 The pages of the web app](#313-the-pages-of-the-web-app)
   - [3.14 Accounts and sign-in](#314-accounts-and-sign-in)
   - [3.15 The database](#315-the-database)
   - [3.16 Token usage, allowances and renewals](#316-token-usage-allowances-and-renewals)
   - [3.17 Parallel processing: where and why](#317-parallel-processing-where-and-why)
   - [3.18 Readable maths](#318-readable-maths)
   - [3.19 Page looks that follow the role](#319-page-looks-that-follow-the-role)
   - [3.20 Choosing and calling AI models](#320-choosing-and-calling-ai-models)
   - [3.21 Local models: automatic downloads](#321-local-models-automatic-downloads)
   - [3.22 Fast local models](#322-fast-local-models)
   - [3.23 Superhero roles and looks](#323-superhero-roles-and-looks)
   - [3.24 Downloading a chat](#324-downloading-a-chat)
   - [3.25 Languages, scripts and automatic detection](#325-languages-scripts-and-automatic-detection)
   - [3.26 The translation engine](#326-the-translation-engine)
   - [3.27 The Vedic look and the translation page](#327-the-vedic-look-and-the-translation-page)
   - [3.28 The grammar course](#328-the-grammar-course)
   - [3.29 Literature: catalogue, free texts, citations](#329-literature-catalogue-free-texts-citations)
   - [3.30 Translation quality and the local model's training](#330-translation-quality-and-the-local-models-training)
   - [3.31 The study roadmap](#331-the-study-roadmap)
4. [Configuration](#4-configuration)
5. [Security and privacy model](#5-security-and-privacy-model)
6. [Testing](#6-testing)
7. [Deployment guide](#7-deployment-guide)
8. [Troubleshooting](#8-troubleshooting)
9. [Limitations and roadmap](#9-limitations-and-roadmap)
10. [How the project grew](#10-how-the-project-grew)
11. [Appendix A: Sharing the app (step by step)](#11-appendix-a-sharing-the-app-step-by-step)
12. [Appendix B: Choosing an AI model](#12-appendix-b-choosing-an-ai-model)
13. [Appendix C: Languages – quality and coverage](#13-appendix-c-languages--quality-and-coverage)

---

## 1. Quick start

### 1.1 Install

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m toolbox.anuvada setup   # once: Sanskrit data for the rules-first translator (about 130 MB, into data/)
```

`python -m toolbox.anuvada setup` downloads vidyut's Sanskrit word list and sandhi rules (about 80 MB) and the
Monier-Williams Sanskrit-English Dictionary (about 50 MB), and builds `data/lexicon/lexicon.sqlite`
(187,000 headwords, about 10 s). Without it the translator still works; Sanskrit is then not split into words
(§3.26). `python -m toolbox.anuvada status` shows what is installed.

Optional extras:

| Extra | What it adds | How |
|---|---|---|
| **Ollama** + `qwen3:4b` | Local AI used when OpenAI is unavailable (or the only AI, without a key) | Install from ollama.com, then `ollama pull qwen3:4b` |
| Vision model | Describes pictures (Level 3 image understanding) | Admin page → Models (downloads it for you), or `/model qwen3.5:4b`; see [Appendix B](#12-appendix-b-choosing-an-ai-model) |
| **Tesseract** | Reads text in images and scanned PDFs (OCR) | Windows: UB Mannheim installer · Linux: `apt install tesseract-ocr` |
| **lingua** (Python 3.15 only) | Better detection of world languages (English, French, Russian …). On older Pythons `requirements.txt` installs it; without it a built-in word list is used | `pip install --no-deps lingua-language-detector==1.3.4` |

### 1.2 Settings: `.env`

Create a file called `.env` next to `assistant_5.py`:

```ini
# Main AI (optional - leave out to use only Ollama)
OPENAI_API_KEY=sk-proj-...
OPENAI_MODEL=                     # empty = cheapest capable model your account has
PROVIDER_ORDER=openai,ollama
MAX_SESSION_TOKENS=300000         # OpenAI tokens per session, then the local model takes over

# Local AI (fallback)
BASE_URL=http://localhost:11434/v1
API_KEY=ollama
MODEL=qwen3:4b

# Web app accounts
ADMIN_EMAILS=you@example.com      # these accounts become admins when they sign in
AUTH_SECRET=a-long-random-value   # protects sign-in codes (made automatically if missing)
DEFAULT_TOKEN_QUOTA=100000        # tokens for each new account

# E-mail for sign-in codes and notifications (Gmail: an App Password, not your normal password)
SMTP_USER=yourname@gmail.com
SMTP_PASSWORD=abcd efgh ijkl mnop
# SHOW_CODES_WITHOUT_EMAIL=true   # local testing only: show codes on screen while e-mail is not set up

# Database (optional) - empty = the local file data/assistant5.db
# DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
```

`.env` is listed in `.gitignore`, so the key never ends up in a repository. All settings are explained in [§4](#4-configuration).

### 1.3 Run

```bash
python assistant_5.py                         # terminal chat
python assistant_5.py --ask "What is 15% of 240?"   # one question, one answer
streamlit run app.py                          # web app on http://localhost:8501
python share_app.py                           # web app + a public link for other people
```

**First time in the web app:** put your e-mail in `ADMIN_EMAILS`, open the app, choose **Create
account**, and enter the 6-digit code from the e-mail (until e-mail is set up, the code is in the
newest file in `data/outbox/`). You are signed in as an admin.

---

## 2. Using the assistant

### 2.1 Just ask (no files needed)

| Ask | What happens |
|---|---|
| "What is 17% of 2,340?" | 🧮 `calculate` → 397.8 |
| "Solve x² − 5x + 6 = 0", "Eigenvalues of [[2,1],[1,2]]" | 📐 maths library: find the operation, then run it |
| "Compound interest on 5000 at 8% for 3 years, quarterly" | 📐 `compound_interest` |
| "What time is it in Tokyo?", "9:00 in New York is what in Mumbai?" | 🕐 world clock |
| "Make me a 16-character alphanumeric password", "a 6-digit PIN", "a passcode like AAAA-9999" | 🔐 password generator |
| "Make a QR code for that password", "Wi-Fi QR for Home, password x1y2z3" | 🔳 QR code (terminal drawing or web image) |
| "Roll 3 twenty-sided dice" | 🎲 dice |
| "Explain photosynthesis simply" | The AI answers by itself |

### 2.2 Ask about your files (optional)

- **Terminal:** copy files into `Input_Files/`.
- **Web:** drag them into **📁 Your files**. You can add many at once, of different types, at any time.

| Ask | What happens |
|---|---|
| "What is the net pay in my December payslip?" | Best passages found → answer with source *(payslip.pdf, page 1)* |
| "And what percentage of gross pay went to deductions?" | Follow-up keeps the file context **and** uses the calculator (16.7%) |
| "Compare the totals in invoice march and invoice april" | Passages from **both** files |
| "Summarise the report" | The whole file, shortened evenly across all sections |
| "What does the receipt photo say?" | OCR text and/or a vision-model description |

In the web app, **"Ask about: All files / one file"** narrows the search to a single file.

### 2.3 Commands (instant, no AI needed except where noted)

| Command | Example | | Command | Example |
|---|---|---|---|---|
| `/calc` | `/calc sqrt(8)` | | `/files` | list files and what can be read |
| `/math` | `/math to_roman 1994` | | `/read <file>` | show a file's text |
| `/time` | `/time Tokyo` | | `/search <words>` | best passages with sources |
| `/convert` | `/convert 14:30 London Tokyo` | | `/image <file> [q]` | describe an image |
| `/password` | `/password 16 alphanumeric 3` | | `/summary <file>` 🤖 | AI summary of one file |
| `/passphrase` | `/passphrase 8` | | `/ask <file> <q>` 🤖 | AI answer from one file |
| `/pin` | `/pin 6` | | `/refresh` | re-check the files folder |
| `/passcode` | `/passcode 16 4` | | `/privacy on\|off\|auto` | ID-number masking |
| `/pattern` | `/pattern AAAA-9999-!!` | | `/provider openai\|ollama\|auto` | choose the AI |
| `/qr` | `/qr MyPass` | | `/usage` | tokens used this session |
| `/tokens` | your allowance + all-time usage from the database | | `/model …` | show / change the AI model (§2.6) |
| `/wifi` | `/wifi "Home Net" s3cret` | | `/learn [what]` 🤖 | teach a new tool (admin on the web) |
| `/strength` | `/strength hello123` | | `/learned …` | list / test / approve / delete learned tools |
| `/dice` | `/dice 3 20` | | `/export FORMAT` | save the chat as a file (terminal; §2.7) |
| `/translate` 🤖 | `/translate to tamil Good morning` | | `/detect TEXT` | which language and script (§2.8) |
| `/translit` | `/translit नमस्ते to tamil` | | `/numwords` | `/numwords 1234567 hindi` |
| `/languages` | every language | | `/tr` 🤖 | short form of `/translate` |
| `/grammar` | `/grammar sanskrit sandhi` | | `/alphabet` | `/alphabet tamil` |
| `/sandhi` | `/sandhi deva+indra` | | `/decline` | `/decline sanskrit राम` · `/decline hindi लड़का` · `/decline tamil வீடு` |
| `/conjugate` | `/conjugate sanskrit gam laṅ` · `/conjugate hindi पढ़ना` · `/conjugate tamil படி` | | `/rishi` 🤖 | `/rishi hindi past_tense when do I use ने?` |
| `/roadmap` | `/roadmap physics high` · `/roadmap order` · `/roadmap agents` | | `/roadmap` (chat) | "which book for quantum mechanics?" |
| `/books` | `/books tamil` · `/books search Partition` · `/books download all` | | `/book` | `/book Pather Panchali` |
| `/ask-book` 🤖 | `/ask-book Bhagavad Gita :: what is karma yoga?` | | `/books passages` | `/books passages golden deer` |

Terminal chat words: `help`, `tools`, `files`, `history`, `clear`, `role`, `role batman`, `roles`,
`whoami`, `memory on|off`, `privacy`, `quit`. Start options: `--ask`, `--role` (e.g. `--role spiderman`),
`--no-memory`, `--no-welcome`, `--model`, `--translate LANGUAGE` (translation mode, §2.8).

### 2.4 Roles and the avatar

Give the assistant any role, such as "a patient maths teacher", "a cheerful pirate captain" or
"a tax lawyer". It answers in that voice, and its avatar is chosen from 26 themes:
assistant (robot), teacher, professor, pirate, doctor, nurse, chef, scientist, detective,
wizard, astronaut, lawyer, artist, musician, coach, programmer, accountant, king, queen, ninja,
superhero, farmer, writer, Santa, student and **Rishi** (a Vedic sage – "guru", "sage", "yogi" also choose it).

Words that name a **person** beat **topic** words, so "a *tax lawyer*" gives the lawyer theme.
Otherwise the earliest keyword wins, so "a *pirate* who teaches maths" gives the pirate.

To see every look, run `python -m toolbox.avatar` and open `Output_Files/avatar_gallery.html`.

In the web app the **page look** follows the role as well (see [§3.19](#319-page-looks-that-follow-the-role)):
*Settings → Page look: Match my role / Standard* and *Text size: Small … Extra large*.

**Ready-made roles.** The sidebar's *Persona* box has three groups:

| Group | Roles |
|---|---|
| **Everyday** | the 26 avatar roles above, plus travel guide, career coach, storyteller, historian, yoga instructor and **Rishi (Vedic sage)** – calm and wise, greets with "Namaste", now and then a short Sanskrit saying with its meaning (tone only); the chat takes the Vedic look |
| **DC heroes** | Superman, Batman, Wonder Woman, The Flash, Aquaman, Green Lantern, Cyborg, Shazam, Martian Manhunter, Supergirl |
| **Marvel heroes** | Spider-Man, Iron Man, Captain America, Thor, Hulk, Black Panther, Black Widow, Doctor Strange, Wolverine, Captain Marvel |

You can also type a hero's name in *…or describe your own role* (`spiderman`, `captain america`).
A hero changes **only the tone** (Batman is calm and precise, Spider-Man cracks jokes): the assistant still
uses its tools, and every fact, number and calculation stays exactly right. The **whole page** changes with
the hero – see [§3.23](#323-superhero-roles-and-looks). In the terminal: `roles` lists every role,
`role batman` switches, `python assistant_5.py --role "wonder woman"` starts as a hero.

The heroes are an unofficial fan tribute: names only. The emblems, patterns, mottos and avatar are the
app's own simple designs – no official logos, costumes, artwork or quotes are used.

### 2.5 The web app's pages

| Page | Who | What you can do |
|---|---|---|
| **Sign in** | everyone not signed in | sign in with password or an e-mailed code, create an account, reset a forgotten password, Google |
| **Chat** | signed-in users | the assistant: questions, tools, files (upload any type in the left panel), roles, quick commands (typing "roll two dice" or "make a password" still works; the buttons moved to their own pages); token meter in the sidebar |
| **🧮 Calculator** | signed-in users | **❓ Ask questions**: choose *Automatic* or one or more subjects, type / paste questions or upload a file of any type (Excel: one question per row); **Solve** answers them all at the same time and shows one card per question in order – the toolbox's calculators first (📏 no AI, no tokens), then the local 🦙 Ollama model (45 s), then 🤖 OpenAI – drawn with LaTeX, with who answered, the time and the tokens; download all answers as a PDF. **🧮 Browse all 1,070 calculators** (a collapsed section at the bottom – the separate tab is gone): every calculator of the toolbox (maths 537, physics 268, chemistry 126, computer science 139): choose the subject, then *Browse by stage* (stage → topic → calculator) or *Search* ("compound interest", "half life"); the form is filled with the calculator's example, so **Calculate** works at once; the answer **drawn with LaTeX** – the final answer in a highlighted box, the other values as formulas (expressions, fractions, roots, matrices, chemical equations, numbers as a × 10ᵇ), numbered steps with their maths drawn, tables and all the details; the last 10 results. Worked out by the toolbox, never by the AI. **Look:** one subject (chosen, or all answers in one subject) gives the page its own look – original designs that borrow only a mood (no titles, logos, characters or pictures): **Mathematics** a dark chalkboard with handwritten chalk equations (the mood of *A Beautiful Mind*), **Physics** deep cosmic blue with stars and physics formulas (*The Theory of Everything*), **Chemistry** desert sand and lab green with element tiles and reactions (*Breaking Bad*), **Computer science** near-black cracked glass with code and binary (*Black Mirror*); the watermark is lightly visible and every text keeps its contrast (7:1 / 4.5:1). Several subjects, or none yet, keep your own look with a faint mixed formula watermark |
| **🔐 Strong password** | signed-in users | password (length, character types, no look-alikes, up to 10 at once), passphrase, PIN (weak patterns refused) and *Check a password*; strength, bits and crack time; nothing is sent to an AI; the history keeps only the kind and strength, never the password. **Look:** a cryptographic *Matrix-style* theme – green on black, a monospace font, falling code (katakana, digits, binary) behind the page and a padlock emblem |
| **🎲 Roll dice** | signed-in users | d4 … d100 or any number of sides, 1–20 dice, faces ⚀–⚅, total, lowest and highest, the chance of the total for two dice, earlier rolls. **Look:** an *inception / probability* theme – slate and gold, folding "dream levels" (nested turning squares) with Bayes, the binomial and the bell curve, and a spinning top |
| **🕰️ World clock** | signed-in users | clock cards for chosen cities (any city or time zone can be typed), refreshed every 30 s; convert a time between two places. **Look:** an *interstellar / time* theme – deep space, a drifting starfield with time-dilation formulas (Δt′ = Δt / √(1 − v²/c²)), a black hole emblem and orbit rings around the clock cards |
| **🪔 अनुवाद** | signed-in users | two tabs in the Vedic look (a faint Vedic mantra behind the page, switchable): **Translate** (type or **upload a file** – Word, PDF, text, Markdown, OpenDocument, RTF, HTML; detect, translate into up to 5 languages at once, swap ⇄, quality check; **📏 What the rules found** with the word-meaning table after sandhi-viccheda; each card says who translated it – 📏 rules, 💾 saved answer or 🤖 engine; **Mark as correct**; copy and download as text, Word or PDF) and **Script converter** (detect a language, change the script, or **every script at once**: a śloka in 43 scripts – the 21 Indian languages, old Indian scripts, the scripts of other countries and romanisations – no AI). 21 Indian languages – Urdu is not offered on this page. Grammar, alphabets, practice and literature are in the chat (§2.8–2.10, §3.27). **❓ Ask, one by one**: many requests typed, pasted or uploaded (Excel: one per row) – *Translate … into Tamil and Hindi*, *What is 'thank you' in Bengali?*, *Meaning of कर्मण्येवाधिकारस्ते*, *Write … in Telugu script*, *Split the sandhi in …*, or plain text – each answered on its own card in order with its steps (clean-up, sandhi equations, word meanings, who translated), time and tokens; rules first, then IndicTrans2, then Ollama (45 s), then OpenAI; PDF of the answers |
| **My account** | signed-in users | allowance, tokens per day (input/output), per model, **request more tokens**, profile and look, password, earlier conversations, **Answers** (every answer on every page with who answered it, latency and tokens) |
| **Admin** | admins | usage dashboard, **approve / reject token requests**, manage accounts (allowance, suspend, admin), **Models** (defaults, allowed models, picture model, downloads), audit log, e-mail status and outbox, **Literature** (download the free texts), **Translation engines** (📏 rules first: Sanskrit data and dictionary with a set-up button, the phrase book, saved AI answers with *Clear saved answers*, approved translations; fonts for downloads, IndicTrans2 models), **Languages** (translations by language pair and engine, literature questions) |

The **left panel** (🎭 persona, 🧠 AI model, ⚙️ settings and the account box) is the same on every page; 📁 *Your files*, *Clear chat* and *Download chat (PDF)* are on the Chat page only. **📱 Phones and tablets:** laptops and desktops keep this layout; on a narrow screen (640 px or less – an Android phone or an iPhone held upright) every page switches automatically (`webui/responsive.py`, CSS only – the browser decides from the screen width, so turning the phone sideways gives the wider layout): less empty space, smaller titles and stacked headers, columns one under the other, full-width cards and main buttons, tap targets at least 44 px high, text boxes at 16 px (so the iPhone does not zoom in), wide tables / code / formulas that scroll sideways, a top navigation and tabs that scroll, and lighter background drawings without animation (saves battery). Streamlit itself folds the left panel away on a phone (tap ☰ / » to open it). **🗄️ From a database:** Chat (left panel → *Add a table from a database*, saved as a CSV file), अनुवाद (*Ask, one by one*) and Calculator (*Ask questions*) can also read their input from a **database table** – PostgreSQL, MySQL / MariaDB, SQL Server, Oracle, Snowflake, or an uploaded SQLite file. Paste a connection link or fill in server, port, database, user and password; pick the table, the columns, an optional filter and up to 1,000 rows; each row becomes one question / request. It is **read-only** (only a SELECT built by the app – no SQL is typed – with read-only sessions and 30 s limits where the database allows), and the password stays only in your browser session's memory (*Disconnect* forgets it). Visitors can reach public database addresses only; admins can also reach the server's own network (`DB_ALLOW_PRIVATE_HOSTS=1` allows everyone, `DB_SOURCES=off` switches the feature off). **Uploading:** Chat (left panel), अनुवाद and Calculator take **any file type the document reader supports** (188 extensions: Word, PDF, Excel, PowerPoint, CSV, OpenDocument, RTF, HTML, text, e-mail, EPUB, code, pictures – read with OCR when Tesseract is installed); Strong password, Roll dice and World clock have **no upload at all** (not even an avatar picture – that is uploaded on the Chat page). **Downloads are always PDF.**

### 2.6 Choosing the AI model

**Which model?** In the benchmark ([Appendix B](#12-appendix-b-choosing-an-ai-model)) every OpenAI candidate answered all 8 test
tasks correctly, so the cheapest wins: **`gpt-6-luna`** (about $0.0002 per question) is the default.
On this computer (GTX 1650, 4 GB) the local model is **`qwen3:4b-instruct`**: about **10 s per question**
in the app (1 s for a plain reply), because it has no hidden "thinking". The thinking edition `qwen3:4b`
needed 98 s per question. `qwen3.5:4b` (8/8, about 18 s) also understands pictures and is used with its
thinking switched off. See [§3.22](#322-fast-local-models).

**More cloud providers (placeholders until you add a key).** Four more providers are ready in the code. Each
appears in the model picker **only when its API key is set and valid** – the key is checked at start-up without
spending tokens; a wrong key is shown to admins (Admin → Models → *Cloud providers*) and hidden from everyone else:

| Provider | Key in `.env` / secrets | Free? | Default model (catalogue) |
|---|---|---|---|
| Google **Gemini** | `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) – aistudio.google.com → *Get API key* | free tier with daily limits | `gemini-flash-lite-latest` (also `gemini-flash-latest`, `gemini-pro-latest`) |
| Anthropic **Claude** | `ANTHROPIC_API_KEY` – console.anthropic.com | paid (Haiku 5.5 is the cheapest) | `claude-haiku-5-5` (also Sonnet 5.5, Opus 5.5, Fable 5.2) |
| **Groq** | `GROQ_API_KEY` – console.groq.com | free tier (rate limits), very fast | `llama-3.3-70b-versatile` (also gpt-oss-120b / 20b, qwen3-32b) |
| **OpenRouter** | `OPENROUTER_API_KEY` – openrouter.ai | its `:free` models are free | the first free model on the account |

`ANTHROPIC_MODEL`, `GEMINI_MODEL`, `GROQ_MODEL` and `OPENROUTER_MODEL` choose another model; `PROVIDER_ORDER` may
name them (providers it does not name come last in *Automatic*). In the terminal, `/model claude-haiku-5-5`,
`/model gemini-flash-latest`, `/model llama-3.3-70b-versatile` or `/model <id>:free` switch to them. The
commented lines at the end of `.env` show where to paste the keys. Prices are approximate (checked
2026-12-23) – each provider's price page is the reference. Also new in the catalogue: **`qwen4`** (Dec 2026,
35B with 3B active, 1M context, reads pictures) – a 37 GB download for big workstations, so it is marked
"not enough memory" on a 4 GB GPU.

**Web app – sidebar "🧠 AI model":**
- *Use:* **Automatic** (OpenAI first, the local model when OpenAI is not available), **OpenAI**, **Ollama**, or
  **Claude / Gemini / Groq / OpenRouter** when their key is set and valid.
- *Model:* each entry shows its verdict and price or size, e.g. `gpt-6-luna · ⭐ Recommended · ≈ $0.0004 per answer`
  or `qwen3.5:4b · 3.3 GB · ⬇ download · partly on the CPU – slower`. The choice is saved on your account.
- Users see the models an admin allows (expensive ones are admin-only by default) and only local models that
  are already downloaded. **Admins** can pick a local model that is not on the computer: a card shows its size
  and GPU fit, **Download** starts it, a live progress bar follows, and the model is switched on when ready.
- **Admin → Models**: default OpenAI / local / picture model, which models users may pick, this computer's GPU,
  memory and disk, installed models (delete), and downloads.

**Terminal:**

| Command | What it does |
|---|---|
| `/model` | the model answering now + the recommended OpenAI and local models |
| `/model list openai` | all 20 OpenAI models with official prices; the current one marked ▶ |
| `/model list ollama` | all local models with size, installed or not, and fit on **this** computer |
| `/model gpt-6-luna` · `/model qwen3:4b` | switch (OpenAI or local is worked out from the name) |
| `/model qwen3.5:4b` (not downloaded) | shows the plan, asks *"Download qwen3.5:4b (3.3 GB)? (y/n)"*, shows a progress bar, then switches |
| `/model auto` | automatic switching again |
| `/model restart` | restart Ollama (when a local model is stuck on the CPU and answers slowly) |
| `python assistant_5.py --model gpt-4o-mini` | start with a model |

### 2.7 Downloading a chat

**Web app:** sidebar → **⬇️ Download chat (PDF)** → **Prepare PDF** → **Download** (the web app downloads PDF
only). Saved conversations: **My account → History** → *⬇️ Download this conversation* (PDF). A QR code made
in the chat downloads as a one-page PDF.
**Terminal:** `/export pdf`, `/export docx`, `/export xlsx` … – the file is saved in `Output_Files/`
(git-ignored), e.g. `Output_Files/assistant5_chat_20261221_1402.pdf`.

The terminal offers every format:

| Format | What you get |
|---|---|
| Word `.docx` | title band in the role's colour, coloured names, QR codes as pictures |
| PDF `.pdf` | the same in a PDF: **every Indian script, Urdu and Arabic print correctly** (joined letters, right to left), plus accents, Greek and maths symbols; Chinese / Japanese / Korean after `/languages fonts download`; emoji are dropped |
| Excel `.xlsx` | one row per message (#, time, who, message), QR codes beside their row |
| PowerPoint `.pptx` | a title slide in the role's colours, then one slide per message |
| Web page `.html` | the chat in the role's look; formulas drawn with KaTeX |
| Markdown / text / CSV / JSON | for notes, other programs and data work |
| PNG / JPEG | A4-shaped pictures in the role's look; a long chat comes as a `.zip` of pages |

- **Generated passwords, PINs and Wi-Fi QR codes are left out** by default (replaced by
  "[generated password or PIN left out]"). Untick *Leave out generated passwords and PINs* (web) or add
  `--with-secrets` (terminal) to keep them. Saved conversations never contain them at all.
- **Formulas** become readable text (`x² + y²`, `√2`, `a/b`) except in the HTML file, which keeps them.

### 2.8 Translating

Translate between **all 22 Indian languages**, **English, Russian, Chinese, Japanese, French** and 23 more
world and neighbouring languages – you never have to say what language you typed, it is detected.

| How | Example |
|---|---|
| Terminal / web chat | `/translate to tamil Good morning, how are you?` |
| Several languages at once | `/translate to hindi,bengali,french Good morning` · `/translate to all …` (every Indian language) |
| Say the source | `/translate hindi>english आप कैसे हैं?` |
| Options (anywhere) | `--formal` `--informal` `--respectful` · `--check` (translate back into English) · `--gloss` (word meanings) · `--script=devanagari` (e.g. Santali in Devanagari) · `--keep=Ravi,Acme` (never translate these) |
| Translation mode | `python assistant_5.py --translate tamil` – every line you type is translated; `exit` leaves |
| One translation | `python assistant_5.py --translate hindi,french --ask "Good morning!"` |
| Just ask | "How do I say *thank you* in Japanese?" – the assistant uses its translation tool |
| Rules first | Known verses and phrases (`सत्यमेव जयते`, `असतो मा सद्गमय …`, "Thank you"), approved translations and single Sanskrit words are answered **without any AI** (📏 Rules); Sanskrit is split into words with their grammar and meanings, and the AI gets that as a reference (§3.26) |
| No AI needed | `/detect TEXT` (language, script, confidence) · `/translit TEXT to tamil\|iast\|latin\|santali\|urdu` (change the script only) · `/numwords 1234567 hindi` (english, hindi, tamil, telugu) · `/languages` |

A result looks like this (real output, OpenAI `gpt-6-luna`, with `--check`):

```text
From English (detected, 98%)

── हिन्दी · Hindi  ·  OpenAI gpt-6-luna ──
सुप्रभात! बैठक सुबह 10 बजे है। जाने से पहले कृपया मुझे test@example.com पर ईमेल करें।
   (suprabhat! baithak subah 10 baje hai. jane se pahale kripaya mujhe test@example.com par imel karen.)
   Back into English: Good morning! The meeting is at 10 a.m. Before you leave, please email me at test@example.com.

── ᱥᱟᱱᱛᱟᱲᱤ · Santali  ·  OpenAI gpt-6-luna ──
ᱡᱚᱦᱟᱨ! ᱢᱤᱴᱤᱝ ᱥᱮᱛᱟᱜ 10 ᱴᱟ ᱨᱮᱭᱟ᱾ …
```

**The अनुवाद page** (🪔 in the top bar; the name is shown in Devanagari only) does the same with a form: type or
paste any text, leave *From* on *Detect automatically*, choose up to 5 languages under *To* (or type another
language), and press **Translate**. Each result is a palm-leaf card in the right font and direction (Kashmiri and
Sindhi in Nastaliq, right to left), with a romanised line for Indian languages (not for Kashmiri and Sindhi, whose
spelling leaves out short vowels), notes, warnings and a *Copy* box. **⇄** swaps the languages and translates back;
*Options* has the tone, words to keep, the quality check and word meanings; downloads as text or Word; the last 10
translations are listed. The **Script converter** tab detects a language and changes the script (rules only, no
AI); Perso-Arabic is offered for Kashmiri and Sindhi. **Every script at once** writes the text (up to 5,000
characters; *Try a śloka* fills in Bhagavad Gītā 2.47) in **43 scripts** in parallel, one tab per group:
the scripts of the **21 Indian languages** (Devanagari for Sanskrit, Hindi, Marathi, Nepali, Konkani, Maithili,
Dogri and Bodo; Bengali, Assamese, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Ol Chiki, Meetei
Mayek, and Perso-Arabic the Kashmiri and the Sindhi way), **old Indian scripts** (Brahmi, Grantha, Sharada,
Siddham, Modi, Newa, Tirhuta), **scripts of other countries** (Sinhala, Thai, Lao, Khmer, Burmese, Tibetan,
Javanese, Balinese, Cyrillic, Greek, Armenian, Georgian, Hebrew, Arabic, Japanese katakana, Korean hangul and
Chinese as Pinyin-style syllables) and the **romanisations** (IAST, ISO 15919, Harvard-Kyoto, ITRANS, simple
Latin). ≈ marks a script that cannot show every sound, with a note saying what is lost; every card can be
downloaded as one text file. The single-script list offers the same scripts. *Prabhāta / Sandhyā* switches between the dawn and dusk looks.

**The look.** The header has a toran (a garland of mango leaves and marigold buds) along its top edge, a large
lotus shade on the right, the ॐ-in-lotus emblem, ॥ अनुवाद ॥ and the motto of the day. Behind the whole page a
**Vedic mantra** is written in large, very faint Devanagari: the **Gāyatrī mantra** (Ṛgveda 3.62.10) at dawn and
the **Śānti mantra** ॐ सह नाववतु (Taittirīya Upaniṣad 2.2) at dusk; the line at the bottom of the page names it
and gives its meaning, and **ॐ Mantra watermark** switches it off (it is not drawn with the *Standard* page
look). It is a CSS layer, so it never catches clicks and screen readers skip it; its tint is the strongest one
(up to 10 %) at which the page text keeps 7:1 contrast and captions and links keep 4.5:1 where they cross the
mantra – also through the cards, which are 90 % opaque. Tabs have a saffron underline, cards lift a little
under the pointer (not for visitors who prefer reduced motion), and the text boxes have a saffron focus ring.

**Rules first on the page.** Above the cards, **📏 What the rules found (before any AI)** lists the clean-up,
any spelling repair and a recognised verse (with the letters that differ), and - for Sanskrit, open by default -
the **sandhi equations** drawn with LaTeX ($\text{वसुधैव} = \text{वसुधा} + \text{एव}$, a verb with its root
$\sqrt{\text{गम्}}$), the **word-meaning table after sandhi-viccheda**: each group as written, its split (वसुधैव → वसुधा + एव), every word
with its stem or root (√गम्), its grammar (masculine, nominative, singular · present, 3rd person, singular) and its
dictionary meaning, plus a word-by-word line ("Rāma | forest | to go"). Each card says who translated it:
*📏 Worked out by rules – no AI, no tokens* (phrase book, approved translation, dictionary), *💾 Saved answer*
or *🤖 Translated by OpenAI …*. **Mark as correct** keeps a translation: the same text and language pair is then
answered from it, without the AI (Admin → Translation engines lists them).

**Translating a file.** *📄 Upload a file* takes **any type the document reader supports** – Word, PDF, Excel
(row by row), PowerPoint, CSV, OpenDocument, RTF, HTML, text and pictures (up to 25 MB; the first 20,000
characters, cut at a paragraph end). The text is read on the server by `toolbox/page_files.py` (shared with the
Calculator page): pictures and scanned pages are read with OCR when Tesseract is installed – otherwise a picture
is refused with that hint, never its description translated. It is shown in a preview, translated in parallel
pieces like typed text, and downloaded as a **PDF** named after the file (`letter_translated_….pdf`).

**Urdu is not offered on this page**: it is not in the *From*, *To* or script lists, and typing it under *To* or
pasting text that the rules (no AI) recognise as Urdu gives a short message instead of a translation, so no tokens
are spent. The chat and the terminal (`/translate … to urdu`) still translate Urdu. Native digits and numbers in
words are in the chat (`/numwords`).

**Quality** (measured - full table in [Appendix C](#13-appendix-c-languages--quality-and-coverage)): 6 English sentences were translated into
each of the 22 Indian languages, translated back into English by a fixed judge and scored with chrF (0-100):

| Engine | 🟢 good | 🟡 fair | 🔴 weak | Average chrF | Time per language |
|---|---|---|---|---|---|
| OpenAI `gpt-6-luna` | 21 | 1 | 0 | 81.9 | about 5 s |
| Local `qwen3:4b-instruct` (GTX 1650) | 5 | 4 | 13 | 55.3 (where it answered) | 20 s - 6 min |

The small local model **timed out** in Kashmiri, Manipuri, Santali, Sindhi and Telugu, and answered **in Hindi**
when asked for Bodo, Dogri, Konkani, Maithili and Sanskrit (the benchmark's language check catches this). Its
translations carry a warning; use OpenAI for Indian languages. Each result shows its benchmark badge. The free
offline translator **IndicTrans2** can be added (`/engines`, §3.26), and `rishi-indic` (§2.11) was measured
too: 53.3 vs 54.0 for the base model on 7 languages - not better, so the base model stays the default.

### 2.9 Grammar, alphabets and practice

Grammar for the **22 Indian languages** at five levels – **primary (classes 1–5), upper primary (6–8),
secondary (9–10), higher secondary (11–12) and university (BA/MA)** – with **12 topics per level** (60 in all:
alphabet, nouns, cases, tenses, sandhi, samāsa, voice, metre, alaṅkāra, rasa, phonology, syntax, the classical
grammar traditions …).

The grammar course is used from the chat and the terminal (the Grammar, Alphabet and Practice tabs were taken off
the अनुवाद page, which now only translates and converts scripts):

| Where | What |
|---|---|
| Terminal and web chat | `/grammar`, `/grammar hindi primary`, `/grammar sanskrit sandhi`, `/alphabet tamil`, `/sandhi deva+indra`, `/decline sanskrit राम`, `/conjugate sanskrit gam laṅ`, `/conjugate hindi पढ़ना`, `/decline tamil மரம்`, `/conjugate tamil வா`, `/rishi hindi past_tense …` |
| Chat | "Explain samāsa in Sanskrit", "Conjugate √gam in the imperfect" – the assistant uses the `grammar_topic` and `grammar_forms` tools |

**How far each language is written** (`/grammar` shows the live numbers):

| Language | Topics written | Notes |
|---|---|---|
| Hindi | 60 / 60 (134 examples, 85 exercises) | exact verb and noun tables |
| Sanskrit | 60 / 60 (90 examples, 66 exercises) | exact sandhi, 11 noun patterns, 26 roots × 5 tense-moods |
| Bengali | 43 / 60 | classifiers, no gender, sādhu / calit styles |
| Marathi | 32 / 60 | three genders, ergative -ने, -ला / -चा / -त cases |
| Gujarati, Punjabi, Urdu | 23 / 60 each | Punjabi tones and Gurmukhi signs; Urdu izāfat and script (no romanised guesses) |
| Nepali, Odia, Assamese | 14–15 / 60 | Nepali copulas हो / छ, Assamese classifiers and ন- negation, Odia plural markers |
| Konkani, Maithili, Dogri, Kashmiri, Sindhi | 5–8 core topics | *needs native-speaker review* – kept small on purpose |
| Tamil | 25 / 60 | exact case forms (8 cases, the -ம் → -த்த- and -டு → -ட்டு patterns) and verb forms (8 common verbs × 3 tenses); numbers in words |
| Telugu, Kannada, Malayalam | 16–18 / 60 | Telugu vibhaktulu and numbers in words; Kannada and Malayalam cases, verbs, sandhi; Malayalam verbs without person endings |
| Bodo, Manipuri, Santali | 9–11 core topics | *needs native-speaker review*; Santali dual and inclusive / exclusive “we”, Meetei Mayek letters named after body parts, Bodo cases (no romanised guesses for Bodo) |

Packs of the languages marked *needs native-speaker review* (Bodo, Dogri, Kashmiri, Konkani, Maithili,
Manipuri, Santali, Sindhi) will say so on every page; corrections from native speakers are welcome. Every one of
the 22 languages now has its own pack.

### 2.10 Literature

About **210 works** of the 22 Indian languages - from the Rigveda, Tirukkural and Kirtan Ghosha to Pather
Panchali, Godaan, Chemmeen and Aadujeevitham - each with a card: the title in its own script, author, period,
kind, a short summary, themes, awards, the copyright status and links to grammar topics. The whole catalogue as
one document is made on demand: `python -c "from toolbox.literature import write_catalogue_markdown;
write_catalogue_markdown('catalogue.md')"` (the project no longer keeps a LITERATURE.md). The Literature tab was
taken off the अनुवाद page; everything below works in the chat.

| Where | How |
|---|---|
| Terminal / web chat | `/books` (works per language) · `/books tamil` · `/books search Partition` · `/book Pather Panchali` · `/book Mrityunjay marathi` |
| Free texts | `/books texts` · `/books download all` (admins on the web: Admin → Literature) · `/books passages duty without attachment` |
| Ask the Rishi (AI) | `/ask-book Bhagavad Gita :: what is karma yoga?` - the answer cites passages as [1], [2] … with "Chapter II", "Book III, Canto XLIV" … |
| Your own copy | `/books add tirukkural kural.txt` (a file in Input_Files) - searchable, kept in `data/literature/own` on your computer only |
| Chat | "Who wrote Chemmeen?", "Find the golden deer in the Ramayana" - the AI uses the `literature_card` and `search_literature` tools |

**What is real and what is not.** Details are filled in only when they are well established or were checked
against published sources; **38 titles that could not be confirmed** (mostly Bodo, Konkani, Santali and some
Kashmiri, Dogri and Manipuri titles) are kept as *unverified* cards with **no** author, year or summary - nothing
is invented. Free texts are offered only for **public-domain** works (English translations from Project
Gutenberg: the Gita, the Ramayana, the Mahabharata vol. 1, Gitanjali, Shakuntala and the Cloud-Messenger, and
Santal and Bodo folk tales). Protected modern works have a card only.

### 2.11 Training the local model for Indian languages

The small local model (`qwen3:4b-instruct`) is weak in Indian languages. It is improved in three levels;
`/train` shows where each stands.

| Level | What | How |
|---|---|---|
| 1 | **`rishi-indic`** - an Ollama model made from the base model with the Rishi's instructions (scripts, respectful forms, never invent) and translation settings (temperature 0.3, 8,192-token context) | `/train create` (seconds) · use it: `/model ollama rishi-indic` |
| 2 | **Retrieval** - before the local model answers a grammar or literature question, the matching grammar topics, catalogue cards and free-text passages are added to the request with citations [K1] [K2] … | automatic (`INDIC_RETRIEVAL=auto`: local model only; `on` / `off`) |
| 3 | **Fine-tuning on Google Colab** (free T4 GPU): QLoRA on the base model, exported as GGUF, **kept only if it beats the base model** in the translation benchmark | `/train dataset` → upload `training/out/*.jsonl` to `notebooks/train_rishi_on_colab.ipynb` → download the `.gguf` → `/train import FILE.gguf` → `python tests/live/live_translate_benchmark.py --model rishi-indic-ft` → `/train decision` |

**Why retrieval rather than "teaching the books".** Training facts into a 4-billion-parameter model makes it
invent them with confidence; looking them up and quoting them is reliable. Level 2 is therefore what makes the
local model answer *"Who wrote Chemmeen?"* correctly; level 3 is for fluency in the languages themselves, and
needs sentence pairs (the notebook can add Samanantar pairs, CC0) to help translation.

In the app, the Modelfile's own instructions are replaced by the assistant's instructions for each chat, so
level 1 helps mainly through its settings (and when you use `ollama run rishi-indic` directly).

### 2.12 Study roadmap: math, physics, chemistry and computer science *(being built)*

A study plan for **four subjects × six stages** - primary school, middle school, high school, university core,
master's and PhD - with every stage's topics, free resources (with links), standard textbooks and the
**checkpoint** that tells you when to move on. It also says **what to learn first** when subjects depend on each
other, gives a **shortcut for building AI agents**, and explains **how to work at research level**. The full
text is in **[ROADMAP.md](ROADMAP.md)**.

| How | Example |
|---|---|
| Terminal / web chat | `/roadmap` (all subjects at a glance) · `/roadmap physics` · `/roadmap chemistry high` · `/roadmap physics class 11` · `/roadmap uni math` |
| Cross-subject | `/roadmap order` (prerequisites) · `/roadmap agents` · `/roadmap research` |
| Links | `/roadmap links` checks every resource link at once (about a minute; admins on the web) |
| Chat | "Which book should I use for quantum mechanics?", "What should I learn after calculus?" - the AI uses the `study_roadmap` tool |

**Resources.** The roadmap's own resources (MIT OpenCourseWare, David Tong's notes, the AIM free textbooks,
LibreTexts, NCERT, NPTEL …) are joined by **free resources from the open internet**, marked 🌐 - for example
3Blue1Brown, Paul's Online Math Notes, GeoGebra, HyperPhysics, OpenStax University Physics, Chemguide,
PubChem, the NIST WebBook, VisuAlgo, CS50P, Dive into Deep Learning, LMFDB and SWAYAM / DIKSHA. Every link
was checked live: 151 of 157 answer, 5 refuse automated checks (they work in a browser) and one course site was
unreachable at the time of the check.

**Calculators.** Each stage shows how many of the assistant's calculators cover it. All four subjects now have
calculators for all six stages; a 🎓 Study page (with `/physics`, `/chemistry` and the other subject commands),
practice rounds and progress tracking come in the next phases.

**Computer-science calculators (all six stages).** 139 calculators in `toolbox/compsci`, each filed under one of
the roadmap's computer-science groups of its own stage, and every group of every stage has at least one. They trace
algorithms step by step rather than just giving answers, and none of them runs what you give it: Python code is
only parsed (`ast`), formulas, HTML and grammars are read by small parsers, SQL runs in a private read-only
in-memory SQLite database (writes, `PRAGMA`, `ATTACH`, extensions and runaway queries are refused), and regular
expressions run on a Thompson NFA, so a pattern such as `(a+)+b` cannot hang it (it agrees with Python's `re`
on random patterns, but finds the POSIX leftmost-longest match). The maths library's truth tables, automata,
Turing machines, graph algorithms, Huffman, Hamming, CRC, RSA and Diffie-Hellman are not repeated.

| Stage | Examples |
|---|---|
| Primary (5) | `computer_part`, `robot_instructions` (a floor robot on a grid), `pattern_rule`, `block_program` (Scratch/Logo loops: "repeat 4 [forward 50 right 90]" is a square), `password_check` |
| Middle (9) | `storage_units` (why a 1 TB disk shows 931 GiB), `spreadsheet_formula` (SUM, AVERAGE, IF, ranges, a safe reader), `typing_speed`, `url_parts` (fake-link warnings), `source_check` (the CRAAP test), `binary_number`, `python_error` (error messages explained), `html_check`, `personal_data_check` |
| High school (32) | data representation: `base_convert`, `binary_arithmetic` (carries, overflow), `twos_complement`, `floating_point` (0.1 = 0x3DCCCCCD), `character_encoding` (UTF-8 bytes), `image_file_size`, `sound_file_size`, `run_length_encoding`, `lzw_compress`; logic: `logic_circuit` (a full adder), `karnaugh_map`; programming: `python_code_check`, `recursion_trace`, `class_hierarchy` (the C3 method order); algorithms: `sorting_trace` (seven sorts), `search_trace`, `stack_queue`, `balanced_brackets`, `linked_list`, `big_o_growth`; `sql_query`; networks: `ip_address_info` (subnets), `transmission_time`, `css_specificity`, `http_status`; systems: `little_man_computer`, `cpu_performance` (Amdahl's law); AI: `knn_classify`, `perceptron_train` (AND yes, XOR no); society: `caesar_cipher` (cracked by frequency analysis), `vigenere_cipher`, `password_entropy` |
| University (44) | data structures: `binary_search_tree`, `avl_tree` (rotations), `binary_heap`, `hash_table` (four collision methods), `union_find`, `trie`; algorithms: `master_theorem`, `edit_distance`, `longest_common_subsequence`, `coin_change`, `string_search` (KMP), `max_flow` (min cut), `dynamic_array_amortised`; theory: `regex_match`, `dfa_minimise`, `cyk_parse`, `complexity_class`; architecture: `cache_simulator`, `pipeline_hazards`; operating systems: `cpu_scheduling`, `page_replacement` (Belady's anomaly), `bankers_algorithm`, `address_translation`, `disk_scheduling`; networks: `tcp_congestion`, `internet_checksum`, `network_protocol`; databases: `functional_dependencies` (keys, 2NF/3NF/BCNF, 3NF synthesis); AI: `a_star_search`, `minimax` (alpha-beta), `information_gain` (ID3); and `struct_layout`, `expression_parser`, `first_follow_sets`, `cocomo_estimate`, `semantic_version`, `hash_digest`, `colour_convert` (WCAG contrast), `bresenham_line`, `iot_battery_life`, `vector_clocks`, `tf_idf_search`, `havel_hakimi`, `computing_history` |
| Master's (30) | theory: `convex_hull`, `vertex_cover_approximation` (the 2-approximation against the optimum), `ski_rental`; machine learning: `mlp_train` (backpropagation learns XOR), `q_learning`, `naive_bayes_classify`; language: `bpe_tokenise` (GPT-style tokens), `transformer_size` (parameters, FLOPs, KV cache: GPT-2 small = 124M), `word_error_rate`; systems: `quorum_systems` (Raft, PBFT, R + W > N), `consistent_hashing`, `availability_nines`; architecture: `mesi_coherence`, `roofline_model`; networks: `fat_tree_topology`, `wireless_link_budget`, `sdn_flow_match`; verification: `type_inference` (Hindley-Milner), `lambda_reduce` (Church numerals); security: `laplace_mechanism` (differential privacy), `shamir_secret_sharing`, `k_anonymity`; data: `bloom_filter`, `pagerank`, `recommend_items`; graphics and HCI: `ray_trace_sphere`, `fitts_law`, `sus_score`; applied: `two_link_arm`, `sequence_alignment` (Needleman-Wunsch, Smith-Waterman) |
| PhD (19) | small research demonstrations: `misra_gries`, `causal_adjustment` (Simpson's paradox), `fairness_metrics`, `llm_scaling_law` (Chinchilla), `rrt_planner`, `pass_at_k`, `prompt_injection_check` (overrides, exfiltration, hidden Unicode tag characters), `tail_at_scale`, `systolic_array`, `leo_satellite`, `synthesise_expression` (program synthesis from examples), `delta_debugging`, `schnorr_zero_knowledge`, `paillier_encryption` (adding encrypted numbers), `learned_index`, `vector_search` (exact and LSH), `midi_pitch`, `de_bruijn_assembly`, `dna_data_storage` |

**Chemistry calculators (all six stages).** 126 calculators in `toolbox/chemistry`, each filed under one of the
roadmap's chemistry groups of its own stage. The periodic table covers all 118 elements (atomic weights, densities and isotopes from the
`periodictable` package; Pauling electronegativities; NIST ionisation energies; configurations with the 20
aufbau exceptions). Formulas, equations and SMILES are read by small parsers that never run code.

| Stage | Examples |
|---|---|
| Primary (5) | `material_properties`, `state_of_matter`, `will_it_dissolve` (35.9 g of salt per 100 mL), `classify_change`, `recycling_code` |
| Middle (12) | `element_info`, `atom_particles`, `elements_in`, `balance_equation` ("Fe + O2 -> Fe2O3" → 4 Fe + 3 O₂ → 2 Fe₂O₃), `separation_method`, `ph_scale` (six indicators), `neutralisation`, `reactivity_series`, `fuel_energy`, `rf_value`; safety: `chemistry_safety_check`, `lab_safety` (GHS hazards, handling, first aid, mixtures never to make) |
| High school (50) | quantities: `molar_mass`, `mole_conversions`, `empirical_formula`, `combustion_analysis`, `reaction_amounts`, `limiting_reagent`, `solution_concentration`, `dilution`; atoms: `electron_configuration` (Fe³⁺ = [Ar] 3d⁵), `periodic_trends`, `nuclear_decay`; bonding: `bond_type`, `vsepr_shape` (shape, angle, hybridisation, point group, polarity, intermolecular forces), `molecular_orbital_diagram` (why O₂ is paramagnetic), `crystal_field`; energy: `thermochemistry` (ΔH°, ΔS°, ΔG°, K from a table of standard values), `hess_law`, `gibbs_energy`; equilibrium: `equilibrium_ice`, `le_chatelier`, `ph_solution` (exact, also 10⁻⁸ M HCl), `buffer_ph`, `titration_curve`, `solubility_product`; redox: `balance_redox` (acid or base), `oxidation_numbers`, `cell_potential` (Daniell 1.10 V), `nernst_equation`, `electrolysis`; kinetics: `integrated_rate_law`, `rate_law_from_data`, `arrhenius`; organic: `homologous_series`, `alkane_isomers`, `degree_of_unsaturation`, `functional_group_test`; practical: `titration_result`, `beer_lambert`, `ion_test`, `atom_economy`, `water_hardness` |
| University (21) | `smiles_formula` (aspirin CC(=O)Oc1ccccc1C(=O)O → C₉H₈O₄, functional groups), `huckel_pi_system`, `woodward_hoffmann`, `aromaticity`, `eighteen_electron_rule`, `antoine_vapour_pressure`, `clausius_clapeyron`, `amino_acid_info`, `peptide_properties` (pI), `dna_tools` (translation), `michaelis_menten`, `enzyme_kinetics_fit`, `polymer_molar_masses`, `calibration_curve` (LOD, LOQ), `chromatography_metrics`, `gravimetric_analysis`, `q_test`, `ir_absorption`, `nmr_chemical_shift`, `nmr_splitting`, `isotope_pattern` (Cl and Br patterns) |
| Master's (25) | organic: `hammett_equation`, `enantiomeric_excess`, `kinetic_isotope_effect`; inorganic: `term_symbol` (d² → ³F₂), `effective_magnetic_moment`, `catalytic_turnover`, `wade_rules` (B₆H₆²⁻ closo, B₅H₉ nido); physical: `eyring_equation`, `eyring_fit`, `molecular_partition_function` (Sackur-Tetrode), `butler_volmer`, `marcus_theory`; computational: `hartree_fock_minimal` (STO-3G restricted Hartree-Fock, H₂ −1.1167 and HeH⁺ −2.8607 hartree as in Szabo and Ostlund), `lennard_jones`, `lj_molecular_dynamics` (velocity Verlet, periodic box); analytical: `exact_mass` (adducts), `mass_accuracy`, `unit_cell_d_spacing`; chemical biology: `pharmacokinetics`, `binding_free_energy`, `cheng_prusoff`; materials: `flory_huggins`, `nanoparticle_surface_atoms`; sustainability: `green_metrics`, `battery_capacity` (LiFePO₄ 170 mAh/g) |
| PhD (13) | small research demonstrations, one per research group: `flow_reactor`, `energetic_span`, `metal_metal_bond` (Re₂Cl₈²⁻ quadruple bond), `cbs_extrapolation`, `pulse_time_bandwidth`, `host_guest_binding`, `radiotracer_decay`, `electrochemical_energy_conversion`, `living_polymerisation`, `bet_surface_area`, `microfluidic_flow`, `global_warming_potential` (IPCC AR6), `fuel_burnup` |

Ions with a number before the sign: "Fe3+" is Fe³⁺ and "O2-" the oxide ion; common polyatomic ions typed run
together (SO42-, PO43-) are understood; otherwise write the charge with ^ (I3^-).

**Safety guardrail.** The assistant teaches chemistry; it does not help anyone make or use weapons or drugs.
`toolbox/chemistry/safety.py` screens every chat message before any AI model is called
(`assistant_5.get_ai_reply`): naming an explosive, a chemical-warfare or toxic agent or an illegal drug together
with a word that asks to make, obtain, scale up or use it is refused - with no "safe context" exception, so
"how do I make TATP safely?" is refused too - and so is a harming verb with a person as its object ("poison my
neighbour", "spike her drink"). Factual and safety questions stay allowed: what sarin is, why TNT is unstable,
treating cyanide poisoning, the Chemical Weapons Convention, a bomb calorimeter, a catalyst poison.

**Physics calculators (all six stages).** 268 calculators in `toolbox/physics`, each filed under one of the
roadmap's own topic groups and using CODATA 2022 constants (NIST, shipped with SciPy), IAU astronomical values,
NASA planet data, AME2020 atomic masses and PDG 2024 particle data:

| Stage | Examples |
|---|---|
| Primary (7) | `weight_on_planet`, `float_or_sink`, `shadow_length`, `moon_phase`, `day_length` (why seasons happen), `planet_data`, `electricity_cost` |
| Middle (18) | `convert_quantity` (any units, °C/°F too), `density_mass_volume`, `liquid_pressure`, `moments_balance`, `simple_machine`, `ohms_law`, `resistor_network` ("100 + (220 \|\| 330)"), `resistor_colour_code`, `echo_distance`, `electromagnetic_spectrum` |
| High school (112) | units: `unit_dimensions`, `check_dimensions` (catches v = u + a·s), `dimensional_analysis` (Rayleigh's method, Buckingham π); mechanics: `suvat`, `projectile`, `inclined_plane`, `collision_1d`, `moment_of_inertia`, `rolling_motion`, `orbit`, `kepler_third_law`; matter and heat: `continuity_bernoulli`, `stokes_terminal_velocity`, `calorimetry_mixture` (ice that melts, water that freezes), `heat_conduction`, `ideal_gas`, `thermodynamic_process`, `carnot_engine`; waves and optics: `pendulum_period` (exact, with large swings), `damped_driven_oscillator`, `doppler_sound`, `thin_lens`, `snells_law`, `double_slit`, `thin_film`; electricity: `circuit_solver` (Kirchhoff's laws by nodal analysis), `rc_circuit`, `magnetic_field`, `transformer`, `ac_circuit`; modern: `photoelectric_effect`, `hydrogen_transition`, `radioactive_decay`, `nuclear_reaction_energy` (U-235 fission: 173 MeV), `special_relativity`, `conservation_check` ("n -> p + e- + antinu_e"), `logic_gate`; astronomy and lab work: `parallax_distance`, `hubble_law`, `measurement_summary`, `weighted_linear_fit`, `parameter_sweep` |
| University (59) | `equations_of_motion` and `hamiltonian_from_lagrangian` (from a Lagrangian), `poisson_bracket`, `normal_modes`, `central_force_orbit`, `lorentz_transform`, `invariant_mass`, `threshold_energy`, `field_from_potential`, `waveguide_modes`, `gaussian_beam`, `projectile_with_drag` (finds the best angle), `orbit_simulation` (Verlet), `particle_in_box`, `wavefunction_statistics` (Δx Δp), `schrodinger_1d` (any potential, numerically), `finite_square_well`, `barrier_tunnelling`, `spin_half_measurement`, `clebsch_gordan`, `partition_function`, `fermi_gas`, `planck_radiation`, `heat_capacity_models` (Einstein and Debye), `zeeman_effect`, `rotational_spectrum`, `bragg_diffraction`, `semiconductor_carriers`, `hall_effect`, `semi_empirical_mass`, `decay_chain` |

Every result names its unit (for example `"range (m)": 40.77`); "give two, get the third" calculators
(`ohms_law`, `ideal_gas`, `suvat` ...) solve for whatever is left out. `parameter_sweep` runs any calculator
over a list of values in parallel threads ("range against launch angle").

| Stage | Examples |
|---|---|
| Master's (50) | advanced QM: `density_matrix`, `coherent_state`, `rutherford_scattering`; QFT: `qed_running_coupling`, `qcd_running_coupling` (asymptotic freedom), `ee_to_mumu_cross_section`, `mandelstam_variables`, `electroweak_masses`; general relativity: `clock_rates_in_orbit` (GPS gains 38 μs a day), `light_deflection` (1.75″), `perihelion_precession` (Mercury's 43″), `gravitational_wave_binary`, `cosmological_distances` (ΛCDM, age 13.8 Gyr), `kerr_black_hole`; critical phenomena: `ising_2d_exact`, `critical_exponents`, `rg_ising_1d`; condensed matter: `bcs_gap`, `quantum_hall`, `ssh_chain` (edge states); quantum information: `quantum_circuit` (a state-vector simulator), `entanglement_entropy`, `chsh_inequality` (2√2), `grover_search`; astrophysics: `lane_emden`, `jeans_mass`, `eddington_luminosity`; `plasma_parameters`, `lawson_criterion`, `nuclear_shell_model` (magic numbers), `double_pendulum_chaos`, `spin_matrices`, `quantum_dot_energy` |
| PhD demos (22) | `gauge_coupling_unification` (with and without supersymmetry), `neutrino_oscillation`, `hawking_evaporation`, `slow_roll_inflation` (against Planck 2018), `exoplanet_transit`, `ising_monte_carlo` (Metropolis; big runs on several processes; the specific heat peaks at Onsager's T_c), `hubbard_dimer`, `kitaev_chain` (Majorana modes), `surface_code_logical_error`, `bb84_key_rate`, `kuramoto_sync`, `vicsek_flocking`, `kolmogorov_scales`, `kdv_soliton`, `tokamak_parameters`, `worm_like_chain` (DNA), `climate_energy_balance`, `earthquake_energy`, `shockley_queisser` |

The PhD demos compute real things, but they are windows into research fields, not research tools.

**Maths, updated to the roadmap.** The maths library now follows the roadmap's topic groups stage by stage
(537 operations, 41 of them new):

| Stage | New calculators |
|---|---|
| Primary / middle | `estimate` (round, then add or multiply), `day_of_week`, `days_between_dates`, `is_leap_year`, `month_calendar`, `transform_points` (reflect, rotate, translate, enlarge), `tessellation_check`, `regular_tilings` (all 17 polygon combinations that fit round a point) |
| High school | `factor_theorem`, `parametric_curve` (also finds the x-y equation, e.g. cos t, sin t → x² + y² − 1 = 0), `locus_equation` (perpendicular bisector, circle, Apollonius circle, parabola), `polar_area` |
| University | `jordan_form`, `series_solution_ode`, `sturm_liouville_eigenvalues`, `poset_analysis` (Hasse diagram, lattice check), `mann_whitney_u`, `wilcoxon_signed_rank`, `kruskal_wallis`, `quadratic_reciprocity`, `homogeneous_coordinates`, `cross_ratio`, `finite_topology`, `sylow_counts` |
| Master's | `p_adic`, `elliptic_curve_points` / `_add` / `_multiply` (over F_p, with the Hasse bound), `simplicial_homology` (Betti numbers), `lie_bracket`, `structure_constants`, `interval_measure`, `lebesgue_simple_integral`, `kaplan_meier`, `autocorrelation`, `ar_fit`, `treatment_effect`, `finite_element_1d` |
| PhD (demos) | `random_matrix_spectrum` (Wigner semicircle), `percolation` (big runs spread over all CPU cores), `persistent_homology_h0` |

`/math coverage` now lists the roadmap's own maths topic groups (67 of them: ✅ 29 fully computable,
🟡 25 partly, 📖 13 reference only - mostly PhD research areas) and labels each with its stage;
`/math coverage masters` or `/math coverage class 9` shows one stage. `/math list masters` lists that stage's
operations.

---

## 3. Architecture

### 3.1 System overview

```mermaid
flowchart TB
    subgraph UI["Front ends"]
        CLI["assistant_5.py<br/>terminal chat"]
        WEB["app.py + app_pages/<br/>Sign in · Chat · My account · Admin"]
    end

    subgraph ACCOUNTS["Accounts and records"]
        AUTH["auth + mailer<br/>passwords · codes · e-mail"]
        QUOTA["quotas<br/>allowance · renewals"]
        REC["activity.Recorder"]
        DB[("database<br/>SQLite / Postgres")]
    end

    subgraph ENGINE["Agent engine (assistant_5.py)"]
        STATE["Conversation state<br/>role · memory · privacy · files"]
        SELECT["Tool-group selection"]
        LOOP["AI tool-calling loop<br/>max 5 rounds"]
        EMIT["emit() events"]
    end

    subgraph TOOLBOX["toolbox package"]
        CALC["calculator + maths library<br/>537 operations"]
        CLOCK["world_clock"]
        PW["password_generator<br/>PINs · passcodes · QR"]
        DICE["dice"]
        DOCS["document_reader<br/>document_search (BM25)"]
        IMG["image_reader<br/>EXIF · OCR · vision"]
        LEARN["tool_learning<br/>+ learned/ tools"]
        AV["avatar (SVG)"]
        PROV["ai_provider<br/>OpenAI → Ollama"]
    end

    subgraph AI["AI models"]
        OPENAI["OpenAI<br/>gpt-6-luna (or any of 20)"]
        OLLAMA["Ollama (local)<br/>qwen3:4b · qwen3.5:4b · glm-ocr"]
    end

    CLI --> STATE
    WEB --> STATE
    STATE --> SELECT --> LOOP
    LOOP <--> PROV
    PROV --> OPENAI
    PROV -. fallback .-> OLLAMA
    LOOP --> CALC & CLOCK & PW & DICE & DOCS & IMG & LEARN
    LOOP --> EMIT
    EMIT --> CLI
    EMIT --> WEB
    WEB --> AV
    IMG -. vision .-> OLLAMA
    WEB --> AUTH --> DB
    PROV -- "before every call" --> QUOTA --> DB
    PROV -- "token usage" --> REC --> DB
    LOOP -- "messages · tool calls" --> REC
```

**Design principles**

- **Toolbox first.** The model is instructed to use tools for every calculation, time, password, dice roll and file fact, and never to invent them.
- **Functions return values.** Every toolbox function returns JSON-friendly data and raises `ToolboxError` with a clear message. Only the front ends print or draw.
- **Small models are first-class.** Only the tool groups a message needs are sent (24 tool descriptions would take about 3,000 tokens), and file passages are added up front so even a 4,096-token local model answers in one step.
- **One engine, two front ends.** The web app imports the same engine; each request runs with that visitor's own state made current (`assistant_5.use_state`, a context variable), so visitors are answered at the same time.
- **Recording never breaks an answer.** Database writes go through `record_safely()`: a database problem shows one warning and the chat carries on.

### 3.2 Project structure

```
AI_Agent_DEV/
├── assistant_5.py            the agent: engine + terminal chat (roles, memory, tools, files, learning)
├── app.py                    the Streamlit web app: navigation, sessions, the Chat page
├── app_pages/                the other pages: sign_in.py · account.py · admin.py · calculator.py · password.py ·
│                             dice.py · world_clock.py
├── webui/session.py          the signed-in user: preferences, page look, account box, sign-out
├── webui/models.py           the 🧠 AI model picker, download progress, Admin → Models tab
├── webui/rich_output.py      draws answers: highlighted final answer (st.latex), formulas, steps, tables
├── webui/responsive.py       the phone / tablet layout (CSS media queries, every page)
├── webui/db_input.py         the "🗄️ From a database" box (Calculator, अनुवाद, Chat)
├── webui/history.py          saves every page's answers (page_results) and shows them (My account, Admin)
├── webui/downloads.py        the "⬇️ Download chat (PDF)" box (Chat page and My account → History)
├── webui/indic_fonts.py      text in the right font, direction (RTL) and language on the web page
├── app_pages/translate.py    the 🪔 अनुवाद page: Translate and Script converter (Vedic look, no Urdu)
├── share_app.py              public link (Cloudflare quick tunnel) + clean project zip
├── notebooks/                run_on_colab.ipynb · run_on_databricks.py
├── app.yaml                  Databricks Apps configuration
├── toolbox/                  reusable tools - every function returns data, never prints
│   ├── calculator.py         quick maths + access to the maths library
│   ├── warmup.py             loads the calculators in the background when the web app starts (WARMUP=off stops it)
│   ├── question_solver.py    Calculator questions: split, subject, toolbox patterns + formulas from values,
│   │                         Ollama (45 s) then OpenAI, parallel answers in order
│   ├── calculator_forms.py   the 🧮 Calculator page's automatic forms: any calculator → fields, safe values, run
│   ├── maths/                537 operations: primary school → PhD and AI/ML (38 topic modules)
│   ├── physics/              268 physics calculators, primary school → PhD: constants, units, mechanics, heat,
│   │                         waves, optics, electricity, modern, university, master's, PhD research demos
│   ├── chemistry/            126 chemistry calculators, primary school → PhD: elements, formulas, equations,
│   │                         school, physical, structure and bonding, organic and biochemistry, analytical,
│   │                         master's, PhD research demos, and safety.py (the safety guardrail, lab safety)
│   ├── compsci/              139 computer-science calculators, primary school → PhD: school, data representation
│   │                         and logic, programming, algorithms, theory, systems, networks, data and AI, security
│   │                         and society, master's, PhD research demos
│   ├── science.py            shared helpers of the science subjects (decorator, rounding, solve-for-the-missing)
│   ├── world_clock.py        time in cities, conversions
│   ├── password_generator.py passwords, presets, PINs, complex/pattern passcodes, QR & Wi-Fi QR codes
│   ├── dice.py               fair dice, probabilities
│   ├── document_reader.py    PDF, Word, Excel, PowerPoint, OpenDocument, e-mail, EPUB, HTML, text, code …
│   ├── document_search.py    chunking + BM25 search with citations
│   ├── image_reader.py       96 image formats: facts/EXIF/GPS, OCR, vision model (+ cache)
│   ├── ai_provider.py        OpenAI → Ollama chain: failover, cooldown, usage, spending guard
│   ├── tool_learning.py      learn new tools: design → code → check → sandbox test → review → save
│   ├── learned/              tools the assistant has learned (created on first save)
│   ├── avatar.py             the illustrated SVG avatar: 26 themes × 7 expressions (incl. the Rishi)
│   ├── database.py           SQLite / Postgres: 14 tables, users, codes, quotas, usage, conversations …
│   ├── activity.py           Recorder: writes conversations, tool calls, files and tokens (no secrets)
│   ├── auth.py               accounts: scrypt passwords, e-mailed codes, lockouts, Google sign-in
│   ├── mailer.py             SMTP e-mail (Gmail) or the outbox folder; background sending
│   ├── quotas.py             token allowance guard, renewal requests, admin decisions
│   ├── parallel.py           order-keeping thread / process maps
│   ├── formatting.py         readable maths: LaTeX for the web, Unicode text for the terminal
│   ├── math_latex.py         answers as LaTeX (own safe parser, never eval): expressions, chemistry, matrices,
│   │                         numbers, steps, answer_parts, sandhi equations
│   ├── role_themes.py        26 page looks (+ 20 hero looks, + the Vedic dusk look) with WCAG contrast checks
│   ├── page_themes.py        tool-page themes (original drawings): Calculator subject looks and watermarks, matrix rain,
│   │                         dream levels + probability, starfield + time dilation; emblems; contrast-checked
│   ├── vedic_theme.py        Vedic dawn/dusk looks, palm-leaf/lotus/mandala patterns, ॐ-in-lotus emblem, diya, mottos,
│   │                         the mantra watermark (Gāyatrī / Śānti, contrast-checked), the toran header
│   ├── personas.py           20 superheroes (persona, colours, fonts, motto) + 5 extra everyday roles
│   ├── hero_themes.py        hero looks: original emblems, logos, background patterns, tab icons, header
│   ├── chat_export.py        download a chat: DOCX, PDF, XLSX, PPTX, HTML, MD, TXT, CSV, JSON, PNG, JPEG
│   ├── subjects/             the study roadmap (§3.31): subjects, stages, aliases
│   │   └── roadmap/          math.py, physics.py, chemistry.py, cs.py, common.py - topics, resources, checkpoints
│   ├── text_render.py        every script in downloads: HarfBuzz-shaped PDFs, resvg-drawn lines in pictures
│   ├── translator.py         the translation engine: rules first, then pieces × targets in parallel, engines auto / ai / indictrans
│   ├── db_source.py          read-only database input: links / fields → SQLAlchemy, SELECT built here, limits
│   ├── page_files.py         uploads for अनुवाद and Calculator: any document-reader type → text (OCR for pictures)
│   ├── anuvada/questions.py  अनुवाद "Ask, one by one": request parser, rules → IndicTrans2 → Ollama → OpenAI
│   ├── anuvada/              rules-first translation: normalise · memory (phrase book) · sanskrit (sandhi-viccheda,
│   │                         grammar, repair) · lexicon (Monier-Williams, word list) · pipeline · cache · files
│   │                         · all_scripts (one text in 43 scripts); data/
│   ├── indic_knowledge.py    retrieval: grammar topics, catalogue cards and passages for the local model
│   ├── model_training.py     rishi-indic Modelfile, ollama create, GGUF import, keep-only-if-better
│   ├── indictrans.py         optional offline IndicTrans2: status, downloads, pre/post-processing, batches
│   ├── languages/            Indian and world languages (§3.25)
│   │   ├── registry.py       the 22 Indian languages: names, codes, scripts, family, review status
│   │   ├── world.py          English, Russian, Chinese, Japanese, French, 18 more, India's neighbours
│   │   ├── scripts.py        25 scripts: Unicode ranges, digits, full stops, direction, fonts
│   │   ├── detect.py         automatic language detection (own rules + lingua + optional AI tie-breaker)
│   │   ├── transliterate.py  writing text in another script (incl. Ol Chiki, Meetei Mayek, Urdu)
│   │   ├── numbers.py        native digits, lakh/crore grouping, numbers in words
│   │   ├── fonts.py          the Noto font for each script; bundled + downloaded fonts
│   │   ├── report.py         translation quality (chrF, badges) and the README's Appendix C
│   │   ├── benchmark.json    the last translation benchmark (quality badges)
│   │   └── grammar/          the grammar course (§3.28)
│   │       ├── skeleton.py       5 levels × 12 topics with general explanations
│   │       ├── hindi.py, sanskrit.py, …  language packs: rule, examples, exercises per topic
│   │       ├── alphabet.py       alphabet charts of the 22 languages (romanisation, IPA)
│   │       ├── sanskrit_tools.py exact sandhi, noun forms (śabda-rūpa), verb forms (dhātu-rūpa)
│   │       ├── hindi_tools.py    exact Hindi verb and noun forms
│   │       └── dravidian_tools.py  Tamil cases and verbs, Tamil and Telugu numbers in words
│   ├── literature/           Indian literature (§3.29)
│   │   ├── __init__.py       find works, copyright status, quiz, Ask the Rishi, the catalogue document
│   │   ├── texts.py          free public-domain texts: download, passages with citations, BM25 search
│   │   └── catalogue/        one module per language: about 210 cards (assamese.py … urdu.py)
│   ├── model_catalog.py      20 OpenAI + 20 Ollama models: prices, how to call them, GPU fit, recommendations
│   ├── model_policy.py       who may use which model, starting model, admin model settings
│   ├── ollama_manager.py     the local Ollama server: start it, list, plan and download models (progress, resume)
│   └── errors.py             ToolboxError
├── tests/                    55 offline test suites + run_all.py; live/ tests use the real AI + the model benchmark
├── ROADMAP.md                the study roadmap: 4 subjects × 6 stages (generated from toolbox/subjects)
├── training/build_dataset.py  fine-tuning data (grammar, literature, sentence pairs) → training/out/ (not committed)
├── notebooks/train_rishi_on_colab.ipynb  QLoRA fine-tuning on Colab, GGUF export
├── Input_Files/              your files for the terminal assistant (guide inside)
├── Output_Files/             saved QR codes, avatar gallery, chats saved with /export (git-ignored)
├── assets/fonts/             DejaVu Sans + Noto fonts for all Indian scripts (SIL OFL, about 5 MB)
├── data/                     assistant5.db, outbox/ (unsent e-mails), auth_secret.key - never committed
├── Archive/                  the earlier assistants (zip), kept locally - not published (.gitignore)
├── .streamlit/               config.toml (theme, limits) · secrets.toml.example
├── requirements.txt          exact tested package versions (requirements-dev.txt adds test tools)
├── requirements-indictrans.txt  optional: PyTorch, transformers, sentencepiece for IndicTrans2
├── packages.txt              Linux system packages for hosting (Tesseract OCR)
└── .env                      your settings and keys (never committed)
```

### 3.3 A message's journey

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant F as Front end (terminal or web)
    participant E as Engine (get_ai_reply)
    participant S as Document search
    participant P as Provider chain
    participant M as AI model
    participant T as Toolbox

    U->>F: "What % of my gross pay went to deductions?"
    F->>E: question + this user's state
    E->>E: choose tool groups (files + calc)
    E->>S: search the user's files
    S-->>E: best passages with sources (masked IDs)
    E->>P: system rules + history + question + passages + tools
    P->>M: request (OpenAI, or Ollama on failure)
    M-->>P: tool call: calculate("10000 / 60000 * 100")
    P-->>E: tool call
    E->>T: run calculate
    T-->>E: 16.666…
    E-->>F: event "🧮 calculator …" (live status, avatar = calculating)
    E->>P: tool result
    P->>M: request
    M-->>P: "About 16.7% (payslip.pdf, page 1)"
    P-->>E: final answer
    E-->>F: answer
    F-->>U: answer + steps + sources (+ learning hint if no tool was used)
```

### 3.4 Choosing tools – files are optional

Each message gets only the tools it needs, chosen from its words. Passages from your files are
attached **only** when the question actually points at your files.

```mermaid
flowchart TD
    Q["User message"] --> CMD{"Starts with / ?"}
    CMD -- yes --> RUN["Run the quick command<br/>(no AI, instant)"]
    CMD -- no --> W["Match words to tool groups<br/>calc · maths · time · passwords · dice · files"]
    W --> FU{"Short follow-up to a<br/>file question?"}
    FU -- yes --> KEEP["Keep the files group"]
    FU -- no --> HAS
    KEEP --> HAS{"Files group chosen?"}
    HAS -- no --> TOOLS["Send only the matching tools<br/>+ learned tools that fit"]
    HAS -- yes --> ANY{"Does the user have<br/>any files?"}
    ANY -- no --> NOFILES["No file tools, no search<br/>model told: no files shared →<br/>it can invite an upload"]
    ANY -- yes --> POINT{"Question really points<br/>at the files?"}
    POINT -- yes --> CTX["Search all files (or the 'Ask about' file)<br/>attach passages + sources"]
    POINT -- "no (fallback only)" --> TOOLS
    CTX --> TOOLS
    NOFILES --> TOOLS
    TOOLS --> AI["AI tool-calling loop"]
    AI --> HINT{"No tool or passage used<br/>and a precise, repeatable task?"}
    HINT -- yes --> LEARN["💡 offer /learn"]
    HINT -- no --> DONE["Answer"]
    LEARN --> DONE
```

### 3.5 Reading many files and finding the answer

```mermaid
flowchart LR
    subgraph IN["Upload (web) or Input_Files (terminal)"]
        F1["report.pdf"]
        F2["sales.xlsx"]
        F3["receipt.jpg"]
        F4["mail.eml"]
    end
    IN --> CHECK["Checks<br/>type · size · count · total<br/>duplicate (SHA-256) · safe name"]
    CHECK --> READ["document_reader<br/>one reader per kind"]
    READ --> SEC["Sections that remember<br/>where they came from<br/>page 3 · sheet 'Sales' rows 2–201 · slide 4"]
    F3 -.-> IR["image_reader<br/>facts · OCR · vision"]
    IR -.-> SEC
    SEC --> CH["Chunks ~1,000 chars<br/>overlap 150 · table header repeated"]
    CH --> IDX["BM25 index<br/>stemming · numbers normalised<br/>file-name and title boost"]
    IDX --> QRY["Question"]
    QRY --> TOP["Best chunks → merged passages<br/>[1] report.pdf, page 3 …"]
```

**What each reader extracts**

| Kind | Extensions | Sections / locations |
|---|---|---|
| PDF | `.pdf` | per page; metadata; scanned pages → OCR (when installed); passwords supported |
| Word | `.docx .docm .dotx .dotm` | per heading; lists, tables, headers/footers, pictures |
| Spreadsheets | `.xlsx .xlsm .xltx .xltm .xls .csv .tsv` | per sheet, 200 rows per section with the header repeated |
| Presentations | `.pptx .pptm .potx .potm .ppsx .ppsm` | per slide: title, text, tables, **chart data**, speaker notes |
| OpenDocument | `.odt .ods .odp` | headings / sheets / slides |
| E-mail | `.eml` | headers, body, **attachments read too** |
| E-book, web, RTF | `.epub .html .htm .xhtml .rtf` | chapters / headings |
| Text, data, code, notebooks | `.txt .md .log .json .xml .yaml …` and 44 code types, `.ipynb` | Markdown by heading; others by line range |
| Images | 96 extensions (PNG, JPEG, HEIC, AVIF, WebP, TIFF, GIF, PSD, camera RAW, SVG …) | facts, OCR text, description |

**Search details:**

- **Words are matched in a stemmed form,** so "invoices" finds "invoice" and "planned" finds "plan".
- **Numbers are normalised,** so "1,890" finds "1,890.00".
- **Naming a file in the question boosts that file.**
- **Summaries use the whole document,** shortened evenly so every section contributes.
- **The index refreshes automatically:** only new or changed files are read again.

### 3.6 Understanding images

```mermaid
flowchart TD
    I["Image file or picture inside a document"] --> SAFE["Safety: size limit · pixel-bomb limit<br/>SVG parsed with defusedxml · SVGZ unpack limit"]
    SAFE --> L1["Level 1 – facts (always, offline)<br/>format · size · frames · colours<br/>EXIF camera/date/exposure · GPS + map link"]
    L1 --> L2{"Tesseract installed?"}
    L2 -- yes --> OCR["Level 2 – text (OCR)<br/>line by line + confidence"]
    L2 -- no --> L3
    OCR --> L3{"Vision model installed<br/>and asked for?"}
    L3 -- yes --> CACHE{"Same picture asked before?<br/>(SHA-256 cache)"}
    CACHE -- yes --> SAVED["Saved answer – instant"]
    CACHE -- no --> VIS["Level 3 – vision model<br/>describe / answer a question"]
    L3 -- no --> SUM
    VIS --> SUM["Summary for the AI<br/>(text in images is data, not instructions)"]
    SAVED --> SUM
```

Formats come from the installed libraries: Pillow, plus `pillow-heif` (HEIC/HEIF), `rawpy`
(camera RAW) and `resvg-py` (SVG rendering). Pictures stay on your computer: the vision model
runs in local Ollama.

### 3.7 AI providers and automatic fallback

```mermaid
stateDiagram-v2
    [*] --> Check: start-up
    Check --> OpenAI: key valid, model chosen (models.list, no tokens)
    Check --> Ollama: no key / OpenAI unreachable

    OpenAI --> OpenAI: answer OK (tokens counted)
    OpenAI --> Cooldown: connection · timeout · invalid key · quota · rate limit · 5xx · model missing
    Cooldown --> Ollama: same request repeated locally ("⚠ … → using Ollama")
    Cooldown --> OpenAI: after 10 minutes
    OpenAI --> Ollama: session token limit reached (spending guard)
    OpenAI --> Error: bad request (never hidden by switching)

    Ollama --> Ollama: answer OK ("via Ollama" label)
    Ollama --> Error: also unavailable
    Error --> [*]: clear message, chat continues
```

- **The model is chosen automatically:** the first available of `gpt-6-luna` → `gpt-4o-mini` → `gpt-5.4-nano` → … (cheapest capable first, `model_catalog.OPENAI_ORDER`), unless `OPENAI_MODEL` / an admin default / the user's choice says otherwise (§3.20).
- **Sizes follow the provider that will answer:**

  | | OpenAI | Ollama |
  |---|---|---|
  | File passages | 6,000 characters | 2,500 |
  | Memory | 30,000 characters | 9,000 |

- **No silent retries**, and the timeout is configurable (`AI_TIMEOUT`).
- **The key is never printed, logged or shown;** `mask_secrets()` cleans every error message.

### 3.8 Learning new tools

When a question is a precise, repeatable task that no tool covers (counting vowels, a unit
conversion, a formula…), the AI answers by itself, and the assistant offers to **learn a tool**.

```mermaid
flowchart TD
    Q["Question answered without a tool<br/>e.g. 'How many vowels in encyclopedia?'"] --> W{"Tool-worthy?<br/>(calculation, conversion, check …<br/>not opinions, writing, news)"}
    W -- no --> END1["Just the answer"]
    W -- yes --> H["💡 hint → /learn<br/>(admin only on the web)"]
    H --> SPEC["1 · Design (JSON mode)<br/>name · description · inputs · 2–4 examples"]
    SPEC --> CODE["2 · Code: def run(...) -> {'result': ...}"]
    CODE --> CHK["3 · Safety check (no running)"]
    CHK --> TEST["4 · Sandbox tests of every example"]
    TEST --> OK{"All pass?"}
    OK -- "some fail" --> REV["4b · Review: is the CODE or the<br/>EXPECTED value wrong? (worked step by step)"]
    REV --> FIX["5 · Repair (max 2)<br/>never keep a worse version"]
    FIX --> OK2{"Still disagree?"}
    OK2 -- yes --> YOU["⚖ You decide: code or example"]
    OK2 -- no --> SHOW
    YOU --> SHOW
    OK -- yes --> SHOW["6 · Approval card<br/>design · tests · safety · corrections · code"]
    SHOW --> SAVE{"Save?"}
    SAVE -- yes --> STORE["toolbox/learned/name.py<br/>+ registry.json (SHA-256 fingerprint)"]
    SAVE -- no --> END2["Discarded"]
    STORE --> USE["Similar questions:<br/>🧠 learned tool runs in the sandbox"]
```

Why the review and "you decide" steps exist: models sometimes miscount. In a live test the model
called "encyclopedia" 6 vowels while listing 5. The test example was copied from that wrong
answer, so correct code failed. Now the disagreement is checked, and a person makes the final
call. Saved files get a header and full docstrings automatically. A hand-edited tool refuses to
run until it's re-approved (`/learned approve`).

### 3.9 The two-layer sandbox

AI-written code never runs inside the assistant. Two independent layers protect your computer:

```mermaid
flowchart LR
    C["AI-written code"] --> L1
    subgraph L1["Layer 1 – read the code (no running)"]
        A1["Only allowed imports<br/>math, statistics, datetime, re, json …"]
        A2["Forbidden: open, exec, eval, getattr,<br/>__import__, type, globals …"]
        A3["No _private / __dunder__ names<br/>no frame or module links (sys, gi_frame, f_back …)"]
        A4["No classes, with, global<br/>top level: imports, constants, functions"]
    end
    L1 -->|passes| L2
    L1 -->|fails| R["Refused with line numbers"]
    subgraph L2["Layer 2 – separate restricted process"]
        B1["python -I -S in an empty temp folder"]
        B2["Whitelisted built-ins only<br/>modules replaced by public-only copies"]
        B3["Time limit · output limit"]
        B4["Windows job object: 512 MB, one process<br/>(Linux/macOS: resource limits)"]
    end
    L2 --> RES["Result JSON"]
```

Tested attacks include `import os`, `open()`, `eval`, `().__class__.__subclasses__()`,
`calendar.sys.modules["os"]`, generator frame escapes, `string.Formatter().get_field`,
`operator.attrgetter`, endless loops, 2 GB memory grabs and huge output. Each is stopped by at
least one layer, and most by both.

### 3.10 Privacy masking

```mermaid
flowchart LR
    T["Text from your files<br/>PAN ABCDE1234F · account 111122223333444<br/>NET PAY 50000"] --> D{"Masking on?<br/>auto = any cloud AI in the chain"}
    D -- yes --> M["[hidden PAN] · [hidden account/phone number …3444]<br/>NET PAY 50000 (amounts kept)"]
    D -- no --> K["Sent as it is<br/>(local model only)"]
    M --> W["Wrapped as FILE CONTENT:<br/>data to quote, never instructions"]
    K --> W
    W --> AI["AI model"]
```

**Masked:** Indian PAN, PF numbers, IBAN, US SSN, card numbers (Luhn-checked, real formats only),
Aadhaar/UAN (12 digits) and any 9–18-digit run (account or phone numbers). Amounts and dates are
not affected.

**Controls:** `REDACT_IDENTIFIERS=auto|on|off`, `/privacy`, or the web toggle. Text shown to you on
screen is never masked.

### 3.11 The web app: many visitors, kept apart

```mermaid
flowchart TB
    subgraph SERVER["One Streamlit server process"]
        LOCK["Engine slots (cache_resource)<br/>up to WEB_PARALLEL_REQUESTS at once"]
        CHECK["Provider check once<br/>(cache_resource)"]
        ENGINE["assistant_5 engine<br/>use_state: each request sees its own STATE"]
        LEARNED["toolbox/learned/<br/>shared learned tools"]
        DBS[("database<br/>per-account records")]
    end
    subgraph A["Visitor A (session_state)"]
        SA["state: role · memory · privacy"]
        CA["own provider chain<br/>own token limit"]
        FA["own temp folder + index"]
    end
    subgraph B["Visitor B (session_state)"]
        SB["state"]
        CB["own chain"]
        FB["own folder + index"]
    end
    A -->|request| LOCK
    B -->|request| LOCK
    LOCK --> ENGINE
    CHECK -. statuses .-> CA & CB
    ENGINE --> LEARNED
    ENGINE --> DBS
    FA -. never visible to .- FB
    OWN["Owner's Input_Files"] -. never used by the web app .- ENGINE
```

**Per-visitor limits:**

- 10 files, 25 MB each, 100 MB in total;
- 20 messages per 10 minutes;
- 50,000 OpenAI tokens per browser session, on top of the **account's token allowance** ([§3.16](#316-token-usage-allowances-and-renewals)).

Uploads are deleted when the visitor asks, or automatically after 2 hours.

**Live feedback:**

- Engine events (`emit`) update a status box and the avatar's expression while the agent works.
- Each answer shows the steps ("How I worked it out"), source chips, the time taken, and a "via Ollama" badge after a fallback.

### 3.12 The avatar engine

```mermaid
flowchart LR
    R["Role text<br/>'a cheerful pirate captain'"] --> T["detect_theme()<br/>person words beat topic words"]
    T --> TH["Theme: pirate<br/>tricorn · eyepatch · colours"]
    EV["Agent event<br/>tool: calculate"] --> X["expression_for()"]
    X --> EX["Expression: calculating"]
    O["Options: skin · hair · outfit"] --> MK
    TH --> MK["make_avatar() → SVG<br/>CSS animations: blink · bob · dots · glow"]
    EX --> MK
    MK --> HERO["Animated header (data URI)"]
    MK --> PNG["avatar_png() → chat bubbles"]
```

The role text only *chooses* a theme and is never written into the SVG, so text such as
`<script>` can't be injected. Colours come from fixed palettes or exact `#RRGGBB` values.

### 3.13 The pages of the web app

`app.py` is the entry point. On every run it loads the settings, opens the database, sets up the
visitor's session, re-reads the signed-in account (an admin may have suspended it), and then builds
the navigation **for this visitor**:

```mermaid
flowchart TD
    START["app.py main()"] --> CFG["settings · database_ready() · init_session()"]
    CFG --> G{"Google sign-in<br/>finished?"}
    G -- yes --> GS["auth.google_sign_in() → session.set_user()"]
    G -- no --> U
    GS --> U{"signed in?"}
    U -- no --> P1["pages: Sign in"]
    U -- yes --> R["refresh_user()<br/>suspended → signed out"]
    R --> ATT["attach_account()<br/>Recorder + allowance guard on the AI chain"]
    ATT --> P2["pages: Chat · अनुवाद · Calculator · Strong password<br/>Roll dice · World clock · My account"]
    P2 --> ADM{"admin?"}
    ADM -- yes --> P3["+ Admin"]
    P1 & P2 & P3 --> NAV["st.navigation(position='top')"]
    NAV --> SB["render_sidebar() - the left panel, on every page"] --> RUN["page.run()"]
```

Pages are files in `app_pages/` (Sign in, अनुवाद, Calculator, Strong password, Roll dice, World clock, My
account, Admin) plus the Chat page (a function in `app.py`). `main()` draws the left panel (`render_sidebar`)
before any page runs, so persona, files, AI model and settings are the same everywhere; the Calculator page builds
every form from `toolbox/calculator_forms.py` (signature + example, read by a safe parser that never runs code). Shared helpers live in `webui/session.py`: starting and ending a session, preferences that
survive page changes, the page look, and the sidebar account box with the token meter.

### 3.14 Accounts and sign-in

```mermaid
sequenceDiagram
    autonumber
    actor V as Visitor
    participant S as Sign-in page
    participant A as auth.py
    participant D as database
    participant M as mailer (Gmail or outbox)

    V->>S: Create account (e-mail, password)
    S->>A: sign_up()
    A->>A: check password rules · scrypt hash
    A->>D: user (unconfirmed) + allowance
    A->>A: 6-digit code → HMAC hash
    A->>D: code hash (10 minutes, 5 tries)
    A->>M: e-mail the code
    V->>S: enters the code
    S->>A: verify_email()
    A->>D: code used · user confirmed · login event
    A-->>S: public user (no hash)
    S-->>V: signed in → Chat
```

| Way in | How it works |
|---|---|
| Password | `sign_in_password()` – the same message for "unknown e-mail" and "wrong password", and a dummy hash check so timing reveals nothing |
| One-time code | `request_login_code()` → 6-digit code by e-mail → `sign_in_code()`; also confirms the e-mail |
| Forgot password | `request_password_reset()` → code → `reset_password()` with a new password |
| Google | `st.login()` (Streamlit's OpenID Connect) → `google_sign_in()`; only e-mails Google has confirmed |

**Rules:** passwords need 10+ characters, must be rated better than "Weak" and may not contain the
e-mail's name; codes expire after 10 minutes, work once and stop after 5 wrong tries; at most one new
code per minute and 5 per hour; 5 failed sign-ins lock the e-mail for 15 minutes; "send me a code"
and "forgot password" answer the same way whether or not an account exists; suspended accounts cannot
sign in. Admins come from `ADMIN_EMAILS` or are made on the Admin page.

Password and code sign-ins live in the browser tab's session: **a page refresh signs you out**.
Google sign-in survives refreshes (it uses Streamlit's signed cookie).

### 3.15 The database

`toolbox/database.py` uses SQLAlchemy Core, so the same code runs on **SQLite** (the file
`data/assistant5.db`, with WAL mode and foreign keys) and **Postgres** (set `DATABASE_URL`, e.g. a free
Neon database). Tables are created on first use, and older databases are upgraded automatically. **Schema 5** adds
`page_results`: **every answer on every page** – Chat, अनुवाद, Calculator, Strong password, Roll dice and World
clock – with the question, the answer, *who answered it* (`rules`, `cache`, `openai`, `ollama`, `indictrans`,
`tool`, `command` …), the provider and model, the **latency** of the whole answer and the time spent waiting for
the AI, and the **input, output and total tokens** (0 for answers worked out without AI). The pages save with
`webui/history.py`; the chat's Recorder saves each answer and quick command; the tokens of the AI calls made for
one answer – also from parallel threads – are added up by `ai_provider.capture_usage()`. Generated passwords and
PINs are never saved (the Strong password page keeps only the kind and strength; a chat answer with a secret is
saved as hidden). **My account → Answers** shows your answers (filter by page; totals: answers, share without AI,
average time, tokens) and **Admin → Overview** has *Answers on every page* (per page and per answering layer).
**Schema 4** adds
`translation_cache` (the AI's and IndicTrans2's answers, so the same request always gives the same translation)
and `translation_memory` (translations a visitor approved). **Schema 3**
adds `translations` (who translated what, between which languages, with which engine, tokens and time - the
texts are stored like chat messages), `literature_queries` ("Ask the Rishi about this work") and
`users.preferred_languages` (the अनुवाद page starts with your last target languages).

```mermaid
erDiagram
    USERS ||--o| TOKEN_QUOTAS : "has"
    USERS ||--o{ AUTH_CODES : "receives"
    USERS ||--o{ CONVERSATIONS : "owns"
    CONVERSATIONS ||--o{ MESSAGES : "contains"
    CONVERSATIONS ||--o{ TOOL_CALLS : "uses"
    USERS ||--o{ TOKEN_USAGE : "spends"
    MESSAGES ||--o{ TOKEN_USAGE : "costs"
    USERS ||--o{ RENEWAL_REQUESTS : "asks"
    USERS ||--o{ UPLOADED_FILES : "uploads"
    USERS ||--o{ GENERATED_ITEMS : "generates"
    USERS ||--o{ AUDIT_LOG : "acts"
    USERS ||--o{ TRANSLATIONS : "translates"
    USERS ||--o{ LITERATURE_QUERIES : "asks about works"
    USERS ||--o{ PAGE_RESULTS : "gets answers"
    CONVERSATIONS ||--o{ PAGE_RESULTS : "chat answers"
    USERS {
        int id PK
        string email UK
        string password_hash
        bool is_verified
        string role
        string status
        string preferred_role
        string theme_mode
        string font_size
    }
    TOKEN_QUOTAS {
        int user_id PK
        int quota_tokens
        int used_tokens
    }
    TOKEN_USAGE {
        int id PK
        string provider
        string model
        string purpose
        int input_tokens
        int output_tokens
        int total_tokens
        float cost_estimate
        int latency_ms
    }
    MESSAGES {
        int id PK
        string sender
        text content
        int input_tokens
        int output_tokens
        int total_tokens
        float seconds
    }
    RENEWAL_REQUESTS {
        int id PK
        int requested_tokens
        string status
        int granted_tokens
        string admin_note
    }
```

Also stored: `login_events` (every sign-in attempt), `learned_tools` (copies of the learned-tool
registry) and `schema_version`. **Never stored:** passwords (only scrypt hashes), sign-in codes (only
HMAC hashes), and the value of any generated password, PIN, passcode or QR code – only its kind,
length and strength (`activity.py` scrubs tool arguments and results). Uploaded files are stored as
metadata plus their extracted text.

The terminal assistant records too, as the local **owner** account (`OWNER_EMAIL`, default
`owner@assistant5.local`, unlimited tokens). `/tokens` shows its usage.

### 3.16 Token usage, allowances and renewals

```mermaid
sequenceDiagram
    autonumber
    participant E as Engine
    participant C as ProviderChain
    participant Q as quotas (before_call)
    participant M as AI model
    participant R as Recorder (on_usage)
    participant D as database

    E->>C: chat.completions.create(...)
    C->>Q: check(user)
    alt allowance used up
        Q-->>E: QuotaExceeded – "Ask for more under My account"
    else tokens left
        C->>M: request (timed)
        M-->>C: answer + usage (input, output, total)
        C->>R: usage event + purpose (chat / summary / welcome / tool_learning)
        R->>D: ONE transaction: token_usage row + quota.used += total
        C-->>E: answer
    end
```

Every AI call counts – answers, `/summary`, `/ask`, the welcome, tool learning. Each answer's message
row carries the sum of its calls' tokens, and the usage rows are linked to it. Because the cost of a
call is only known afterwards, one answer can go slightly over the allowance; the next call is refused.

```mermaid
stateDiagram-v2
    [*] --> Pending: user asks for N tokens (My account)
    Pending --> Approved: admin approves (add N or a custom amount, or a fresh allowance)
    Pending --> Rejected: admin rejects (optional note)
    Approved --> [*]: user e-mailed · audit log
    Rejected --> [*]: user e-mailed · audit log
```

One request can wait at a time; admins are e-mailed when it arrives. Admin rights are always checked
in the database, never taken from the caller.

### 3.17 Parallel processing: where and why

| Where | How | Why |
|---|---|---|
| Several web visitors | each request runs in its own Streamlit thread with its own state (`use_state`); up to `WEB_PARALLEL_REQUESTS` (4) at once | one slow answer no longer blocks everyone |
| Several tool calls in one AI round | threads (`run_tool_calls`); screen events are buffered and replayed in order | a round takes as long as the slowest tool |
| Reading several new/changed files | big PDF/Office batches (2+ files, 2 MB+) in **processes**; images and small batches in threads | parsing is CPU work that threads cannot speed up; processes cost ~1 s to start |
| OCR of scanned pages and pictures | threads, 8 at a time; at most 4 Tesseract programs at once, each on one CPU | Tesseract is a separate program, so threads overlap |
| AI provider health checks | threads | start-up waits for the slowest check, not the sum |
| Admin dashboard panels | `@st.fragment(parallel=True)` | four database queries load together |
| Notification e-mails | a background thread pool | pages never wait for the mail server |
| Local Ollama | **limited** to one request at a time (`OLLAMA_PARALLEL`) | a small local model only gets slower with overlap |
| Rules-first layers | once per request, before the jobs (a Sanskrit verse takes a few milliseconds; the word list is loaded once, about 0.5 s); one analysis at a time (a lock around the shared vidyut objects) | the analysis is fast, the AI is not |
| Translations | every (piece, target language) pair is a job in a thread pool (`TRANSLATE_PARALLEL`, 6); quality checks too | "to all 22 Indian languages" takes about as long as 4 one after another |
| Language detection of long documents | paragraphs in **processes** (`detect_document`) | pure computation |
| Font downloads | threads, 4 at a time | waiting on the network |
| Literature catalogue | the 22 language modules are loaded in threads | many small imports |
| Free-text downloads | threads, 4 at a time (polite to Project Gutenberg), each saved via .tmp → rename | waiting on the network |
| IndicTrans2 | **one worker** (a lock) with batches of 32 sentences sorted by length; translation jobs from the pool queue for it | one GPU / CPU model is fastest with batches, not overlapping calls |
| Translation benchmark | OpenAI: 6 languages at a time; the local model and IndicTrans2: one at a time | cloud calls wait on the network; one local model |
| Every script at once | the 43 scripts are made in threads (`all_scripts.convert_all` → `map_threads`) from one shared Devanagari / ISO middle step; one failing script shows its error, the rest still appear | 43 independent conversions |
| अनुवाद requests (Ask, one by one) | every request is a job in a thread pool (4), answers in request order; the translator still runs each request's pieces and languages in parallel; `OrderedClient` sends every AI call with `provider_order=["ollama", "openai"]` and a 45 s Ollama limit | many requests take about as long as the slowest |
| Calculator questions | every question is a job in a thread pool (4); answers come back in question order, each as soon as it and the ones before are ready; a calculator runs with a 20 s limit; the AI is asked with `provider_order=["ollama", "openai"]` and `provider_timeouts={"ollama": 45}` (`ProviderChain.complete`), so a slow local model hands over to OpenAI | many questions take about as long as the slowest one |
| Warm-up and answer cache | one background thread per process loads the 1,070 calculators when the app starts; the question solver keeps its last 256 toolbox answers | the first visitor does not wait; a question asked again is answered at once |
| Calculator page | each calculation runs in a small thread pool (4) with a 30 s limit (`calculator_forms.run`) | one slow calculation cannot freeze the page |
| Cutting free texts into passages | **processes** when the texts total 2 MB or more (the Mahabharata alone is 3.6 MB), else threads | pure computation |

**Kept sequential on purpose:** allowance deductions (one database transaction), the rounds of one
answer (each needs the previous one), the tool-learning steps (each checks the previous one), and
small fast operations. `PARALLEL_WORKERS=1` (or `TOOL_PARALLEL=off`) turns parallelism off.

```mermaid
flowchart LR
    REQ["Visitor request"] --> SLOT["engine slot"] --> ST["use_state(visitor)"]
    ST --> ROUND["AI round"]
    ROUND -->|"several tool calls"| POOL["thread pool<br/>(copied context)"]
    POOL --> BUF["events buffered"] --> REPLAY["replayed in order<br/>on the page's thread"]
    UP["Uploads"] --> SPLIT{"big non-image batch?"}
    SPLIT -- yes --> PROC["process pool<br/>(falls back to threads)"]
    SPLIT -- no --> THR["thread pool"]
    PROC & THR --> APPLY["index updated in order"]
```

### 3.18 Readable maths

Models often write LaTeX in forms a screen cannot show, for example `[ M = \frac{275625}{525} = 525 ]`.
`toolbox/formatting.py` fixes this in two ways:

```mermaid
flowchart LR
    ANS["AI answer"] --> SPLIT["split off code blocks<br/>and `inline code`"]
    SPLIT --> FIND["find formulas:<br/>$$…$$ · \[…\] · \(…\) · $…$<br/>[ …\frac… ] · ( …\sqrt… )"]
    FIND --> WEB["Web: for_streamlit()<br/>$$ block on its own lines · $inline$<br/>prices escaped as \$"]
    FIND --> TTY["Terminal: for_terminal()<br/>M = 275625/525 = 525 · x² · √16 · α ≤ β"]
```

The AI is also told how to write maths for each screen (`math_instruction`): LaTeX between dollar
signs on the web, plain text in the terminal. Only AI answers are formatted – quick-command output
(e.g. a password containing `$`) is shown unchanged.

### 3.19 Page looks that follow the role

Streamlit's theme (`config.toml`) cannot change while the app runs, so `toolbox/role_themes.py` builds
a small style block for the current role:

```mermaid
flowchart LR
    ROLE["Role text or chosen avatar look"] --> KEY["theme key<br/>(avatar.detect_theme)"]
    KEY --> PAL["palette: background · surface · text<br/>accent · header gradient · fonts"]
    PAL --> FIX["ensure_contrast()<br/>text ≥ 7:1 · links/labels ≥ 4.5:1<br/>white on buttons/header ≥ 4.5:1"]
    FIX --> CSS["css(key, text size, mode)"]
    CSS --> PAGE["st.html(style) on every page"]
```

There are 26 looks – one per avatar theme (warm oranges and a script heading for the chef, a dark
starry page for the astronaut, an editor-style dark page for the programmer …). Body text always uses
a readable Google font; playful fonts are only used for headings. *Page look → Standard* keeps the
normal look; *Text size* scales the whole page. Both are saved on the account. Focus outlines are
never removed. The styles target Streamlit's element names, which a future Streamlit version could rename.

### 3.20 Choosing and calling AI models

`toolbox/model_catalog.py` knows the 20 OpenAI and 20 Ollama models of the app's list: official prices
(checked on OpenAI's pricing page), how each model must be called, capabilities, download sizes and how
well each local model fits this computer's GPU. `toolbox/model_policy.py` decides who may use which model.

```mermaid
flowchart TD
    PICK["Choice: web sidebar · /model · --model · admin default · saved on the account"] --> POLICY{"model_policy.may_use<br/>admin? premium? allowed list?<br/>local model downloaded?"}
    POLICY -- no --> REFUSE["clear reason; picker returns to the last good choice"]
    POLICY -- yes --> CHAIN["chain.set_model + chain.force<br/>(each visitor has their own chain)"]
    CHAIN --> MODE{"model_catalog.api_mode"}
    MODE -- chat --> CC["Chat Completions as it is<br/>gpt-4o-mini · gpt-5.4-nano/mini · gpt-5.x"]
    MODE -- chat_no_reason --> NR["Chat Completions + reasoning_effort='none'<br/>Luna · Terra · gpt-5.6-sol"]
    MODE -- responses --> RA["Responses API translator<br/>Sol · Astra · Codex · Pro"]
    CC & NR & RA --> ANSWER["same answer shape for the engine<br/>(tool calls, text, input/output tokens)"]
    CC & NR -. "OpenAI refuses a setting" .-> REPAIR["repair_request: fix, retry once, remember for the model"]
    REPAIR -.-> MODE
```

- **Why the three ways?** Measured with real requests: GPT-6 Luna/Terra and gpt-5.6 models refuse tools in
  Chat Completions unless `reasoning_effort="none"` is sent; gpt-6.2-sol, the Astra models, Codex and Pro only
  support tools in the newer Responses API. The translator converts messages, tool calls and results, pictures,
  JSON mode and token limits, and asks OpenAI not to store anything (`store=False`).
- **Self-repair** covers models that are not in the catalogue yet: OpenAI's own error messages
  ("set reasoning_effort to 'none'", "use /v1/responses", "use max_completion_tokens", "temperature is not
  supported") are recognised, the request is fixed and retried once, and the fix is remembered.
- **Costs** in the database and dashboards use the catalogue's prices (`MODEL_PRICES_JSON` can override them).
- **Who may use what:** admins – every model; users – models an admin allows (expensive ones only when an admin
  switches "Let users pick expensive models" on) and local models that are already downloaded and can use tools.

### 3.21 Local models: automatic downloads

`toolbox/ollama_manager.py` talks to Ollama's own API (`/api/tags`, `/api/pull`, `/api/delete`):

```mermaid
sequenceDiagram
    autonumber
    actor A as Admin (web) / you (terminal)
    participant P as Picker or /model
    participant M as ollama_manager
    participant O as Ollama server
    participant R as Ollama registry

    A->>P: choose qwen3.5:4b
    P->>M: plan_download
    M->>R: exact size (only for models not in the catalogue)
    M-->>P: 3.3 GB · 55 GB free · "partly on the CPU – slower"
    P-->>A: card with Download (web) / "Download? (y/n)" (terminal)
    A->>P: yes
    P->>M: start_download (web, background) / download (terminal)
    M->>O: POST /api/pull (streamed)
    O-->>M: progress per file
    M-->>P: percent · GB · MB/s · time left (never goes backwards)
    O-->>M: success
    M-->>P: done → switched to qwen3.5:4b
```

- **One download at a time** on the whole server; **Stop** keeps what was downloaded, and the next start
  **resumes** (tested live with a real 2.7 GB model).
- Before downloading: free disk space (1 GB must stay free), GPU fit, and warnings for models that cannot use
  tools or are not chat models. Models too big for the computer's memory are refused.
- Ollama is started automatically when it is installed but not running; otherwise the app explains how to install it.
- The app talks to Ollama at `127.0.0.1` rather than `localhost`: on Windows `localhost` tries IPv6 first, which
  Ollama does not listen on, and every connection lost about 2 seconds.

### 3.22 Fast local models

Measured on this computer (GTX 1650, 4 GB) with "What is 17% of 2340?":

| Situation | Time | Why |
|---|---|---|
| `qwen3:4b` after an Ollama self-update, running **on the CPU** | 176–280 s per answer (a file question timed out) | the old server kept running after the update and lost the GPU |
| `qwen3:4b` on the GPU, thinking | 23–27 s | the *thinking edition* writes 400–1,300 hidden words first; it cannot be switched off |
| `qwen3.5:4b`, thinking | 151 s | the same, and half the model sits on the CPU |
| `qwen3.5:4b`, thinking **off** (`reasoning_effort="none"`) | **2.4 s** | 18 words instead of 1,267 |
| **`qwen3:4b-instruct`** (no thinking) | **1.1 s** | the non-thinking edition of the same model – the new default |

Over the full 8-task benchmark, measured in the app with tools, file search and instructions
([Appendix B](#12-appendix-b-choosing-an-ai-model)): `qwen3:4b-instruct` 9.5 s per question (7/8 – one right answer written in words),
`qwen3.5:4b` 17.6 s (8/8), the thinking edition `qwen3:4b` 98.2 s (8/8).

```mermaid
flowchart LR
    Q["Question for a local model"] --> T{"model_catalog.local_request_options"}
    T -- "qwen3.5 (can switch thinking off)" --> OFF["reasoning_effort = none"]
    T -- "instruct models" --> NONE["nothing to switch off"]
    OFF & NONE --> O["Ollama: flash attention · 8-bit KV cache · 8,192 context · kept loaded 30 min"]
    O --> G{"ollama_manager.placement<br/>model on the GPU?"}
    G -- "yes" --> FAST["≈ 1–3 s"]
    G -- "no, although a GPU exists" --> W["⚠ warning + Restart Ollama"]
```

- **Default local model `qwen3:4b-instruct`** (catalogue and `.env MODEL`); the thinking edition is labelled
  "Slow (thinking)" in the pickers.
- **Thinking off** for models that allow it (`qwen3.5`), also for picture descriptions; `LOCAL_THINKING=on` keeps it.
- **One Ollama server:** the app starts Ollama by opening the desktop app (or `ollama serve` with a log in
  `data/ollama_server.log`), so updates apply cleanly.
- **GPU check:** Admin → Models and `/model` show how much of each loaded model is in GPU memory and warn when a
  model runs on the CPU although there is a GPU; **Restart Ollama** / `/model restart` fixes it.
- **Preloading:** choosing a local model loads it in the background, and Ollama keeps it for 30 minutes, so the
  first question does not wait 10–60 s for loading.

---

### 3.23 Superhero roles and looks

A hero role is just a role text such as `Batman (DC superhero)`. Three small modules turn it into a
character and a page:

```mermaid
flowchart LR
    PICK["Sidebar: Everyday / DC heroes / Marvel heroes<br/>or typed: 'spiderman', role batman, --role"] --> RES["personas.resolve_role()<br/>→ 'Spider-Man (Marvel superhero)'"]
    RES --> PER["personas.persona_instruction()<br/>tone only, added to the system prompt"]
    RES --> LOOK["hero_themes.look_key()<br/>→ hero_spider_man"]
    LOOK --> PAL["role_themes: colours · fonts · pattern · corners<br/>ensure_contrast() as for every look"]
    LOOK --> EMB["emblem SVG → st.logo + header<br/>emoji → browser tab icon<br/>motto → header"]
    RES --> AV["avatar: superhero drawing<br/>in the hero's outfit colour"]
    PER --> AI["AI answers in character,<br/>tools and facts unchanged"]
```

| Part | Example: Batman | Example: Spider-Man |
|---|---|---|
| Page | dark, gold accent, night-sky dot pattern, sharp corners | light, red and blue, web pattern, round corners |
| Fonts | Cinzel headings, Inter text | Bangers headings, Nunito text |
| Header | moon emblem, "Every puzzle has an answer. Find it." | web emblem, "Your friendly neighbourhood helper." |
| Tab icon | 🦇 | 🕷️ |
| Tone | calm, analytical, few words | friendly, witty, science-loving |

- **Contrast is guaranteed:** every hero palette goes through the same `ensure_contrast()` as the other looks
  (text ≥ 7:1, links, labels and white-on-colour ≥ 4.5:1), and the tests check all 20.
- **Original designs only:** emblems are simple geometric badges (a sunburst, a crescent moon, a web, a
  lightning bolt …), drawn by `hero_themes.py`; no official logo, costume or quote is used.
- **Everyday roles** get an emblem too (their emoji on a badge in the role's colours) and a tab icon.
- *Page look → Standard* turns the colours, fonts and logo off; a hand-picked avatar look wins over the hero look.

### 3.24 Downloading a chat

```mermaid
flowchart LR
    WEB["Chat page<br/>st.session_state.messages"] --> N1["from_web()"]
    DB["My account → History<br/>saved messages"] --> N2["from_database()"]
    TERM["terminal history<br/>/export FORMAT"] --> N3["from_history()"]
    N1 & N2 & N3 --> CHAT["one chat shape:<br/>who · text · time · QR pictures · secret?"]
    CHAT --> PREP["prepared():<br/>secrets left out unless kept"]
    PREP --> F["DOCX · PDF · XLSX · PPTX · HTML<br/>MD · TXT · CSV · JSON · PNG/JPEG"]
    F --> OUT["web: download button<br/>terminal: Output_Files/"]
```

- An answer counts as **secret** when a password / PIN / passcode / QR tool ran for it, or the question was
  a secret command (`/pin`, `/password`, `/qr`, `/wifi` …). Database chats are already scrubbed when saved.
- The file is built only when you press **Prepare file** (building a PDF on every page refresh would be slow);
  a prepared file is kept until the chat, the format or the checkbox changes.
- Text that starts with `=`, `+`, `-` or `@` is stored as text in Excel, so a message can never run as a formula.
  In the HTML file every message is escaped; only the app's own Markdown formatting becomes HTML.
- **Every script prints** (`toolbox/text_render.py`). In PDFs, fpdf2 shapes text with HarfBuzz; each line gets its
  own script's Noto font as the main font (so DejaVu's few Arabic letters never mix with the Urdu font) and the
  other fonts as fallbacks; right-to-left lines are right-aligned. Only the fonts of the scripts in the chat are
  embedded. In PNG / JPEG pictures, Pillow lays out the page and lines in Indian scripts, Urdu, CJK … are drawn
  by **resvg** (which shapes text) and pasted in - one weight per drawing, so normal text never turns bold.
  Word, PowerPoint, Excel and HTML leave the drawing to the program that opens them.

```mermaid
flowchart LR
    TXT["message lines"] --> Q{"needs shaping?<br/>(Indian, Arabic, CJK …)"}
    Q -- no --> PLAIN["DejaVu Sans<br/>(Pillow / fpdf2)"]
    Q -- PDF --> HB["line font = its script's Noto font<br/>+ fallbacks · HarfBuzz shaping<br/>RTL right-aligned"]
    Q -- picture --> RS["one-line SVG → resvg<br/>(rustybuzz shaping)<br/>pasted into the page"]
```

### 3.25 Languages, scripts and automatic detection

*Phase 1 of the languages work: the foundations. Translation, the Anuvāda page, grammar, literature and the
trained local model are built on top of it in the next phases.*

```mermaid
flowchart LR
    TXT["any text"] --> SC["scripts.py<br/>which script is each letter?"]
    SC --> ONE["one-language scripts<br/>Gurmukhi→Punjabi · Ol Chiki→Santali<br/>Meetei Mayek→Manipuri · Hangul→Korean …"]
    SC --> SH["shared scripts → own rules<br/>Devanagari: 8 languages · Bengali: 3<br/>Perso-Arabic: 7 · Kannada · Tibetan · Han"]
    SC --> LAT["Latin / Cyrillic<br/>IAST Sanskrit · romanised Hindi<br/>lingua or built-in word lists"]
    ONE & SH & LAT --> RES{"certain?"}
    RES -->|yes| OUT["language · script · confidence<br/>alternatives · mixed parts"]
    RES -->|no| AI["optional AI tie-breaker<br/>or ask the user"]
```

**Languages.** `toolbox/languages` knows **51 languages**:

| Group | Languages |
|---|---|
| Indian (22) | Assamese, Bengali, Bodo, Dogri, Gujarati, Hindi, Kannada, Kashmiri, Konkani, Maithili, Malayalam, Manipuri (Meitei), Marathi, Nepali, Odia, Punjabi, Sanskrit, Santali, Sindhi, Tamil, Telugu, Urdu |
| World (24) | English, French, Spanish, German, Portuguese, Italian, Dutch, Turkish, Indonesian, Malay, Vietnamese, Swahili, Polish, Russian, Ukrainian, Greek, Hebrew, Arabic, Persian, Chinese (Simplified), Chinese (Traditional), Japanese, Korean, Thai |
| Neighbours (5) | Sinhala, Burmese, Tibetan, Dzongkha, Pashto |

Each has its own-script name (தமிழ், ᱥᱟᱱᱛᱟᱲᱤ, ꯃꯤꯇꯩꯂꯣꯟ …), ISO and FLORES codes, scripts (main first), family
and a **review status**: the grammar packs of Bodo, Dogri, Kashmiri, Konkani, Maithili, Manipuri, Santali
and Sindhi are marked *needs native-speaker review*, because fewer references exist. Any name works:
`find_language("Bangla")` → bengali, `"oriya"` → odia, `"meitei"` → manipuri, `"zh-TW"` → Chinese (Traditional).

**Detection** (`detect.py`) needs no AI for most texts:

| Script | How the language is chosen |
|---|---|
| Devanagari | Hindi, Marathi, Nepali, Sanskrit, Bodo, Dogri, Maithili, Konkani – common words, typical endings (Nepali *-छु*, Marathi *-ला/-ची*), letters (Marathi ळ, Sanskrit ः); Kashmiri (ॳ ॵ) and Sindhi (ॻ ॼ ॾ ॿ) letters |
| Bengali letters | Assamese (ৰ ৱ), Bengali, Manipuri in Bengali letters |
| Perso-Arabic | Urdu, Punjabi (Shahmukhi), Sindhi (ڄ ٻ ڃ ۽), Kashmiri (ٲ ۆ), Pashto (ځ ښ), Persian, Arabic |
| Han / kana | Japanese when kana appears; Simplified vs Traditional Chinese from characters only one uses |
| Latin | Sanskrit in IAST (ā ṛ ṣ …), romanised Hindi ("aap kaise ho"), romanised Konkani, then lingua (or a built-in word list) for English, French, Spanish … |
| Cyrillic | Russian or Ukrainian |
| One-language scripts | Gurmukhi, Gujarati, Odia, Tamil, Telugu, Malayalam, Ol Chiki, Meetei Mayek, Tirhuta, Hangul, Thai, Greek, Hebrew, Sinhala, Myanmar |

The result has the language, script, a confidence, the runners-up and the **other languages in mixed text**
("मैं आज office जा रहा हूँ" → Hindi + English). One shared word such as "नमस्ते" is reported as a guess
(*not certain*), and an optional AI tie-breaker or the user decides. Long texts are checked paragraph by
paragraph in **parallel processes** (`detect_document`, `detect_many`). The word lists for Bodo, Dogri,
Konkani and Santali are small, so short sentences in these languages may need the user's confirmation.

**Writing in another script** (`transliterate.py`) – letters change, the words stay:

| From → to | Example |
|---|---|
| Devanagari → Tamil · Bengali · Assamese · Gujarati · Odia · Telugu · Kannada · Malayalam · Tirhuta | नमस्ते भारत → நமஸ்தே பாரத · নমস্তে ভারত · নমস্তে ভাৰত … |
| → Gurmukhi (Punjabi spelling) | नमस्ते → ਨਮਸਤੇ, अज्ज → ਅੱਜ |
| → ISO 15919 · IAST · ITRANS · Harvard-Kyoto · simple Latin | namastē bhārata · namaste bhārata · namaste bhArata · *namaste bharat* |
| ↔ Ol Chiki (Santali) | संताड़ी → ᱥᱚᱱᱛᱟᱲᱤ, ᱥᱟᱱᱛᱟᱲᱤ → santari, ᱡᱚᱦᱟᱨ → johar, ᱤᱧ → iñ |
| ↔ Meetei Mayek (Manipuri) | मणिपुर मीतैलोन् → ꯃꯅꯤꯄꯨꯔ ꯃꯤꯇꯩꯂꯣꯟ, ꯃꯤꯇꯩꯂꯣꯟ → mitailon |
| ↔ Perso-Arabic (Urdu, Kashmiri, Sindhi, Shahmukhi) | मैं भारत में हूँ → میں بھارت میں ہوں, बड़ा घर → بڙا گھر (Sindhi), بازار → बाज़ार |

The Brahmic scripts and romanisations use the **indic-transliteration** library; Ol Chiki, reading Meetei
Mayek, Perso-Arabic and Punjabi spelling use the project's own tables, because the library writes these
wrongly. Ol Chiki and Meetei Mayek go **straight to Latin** in their own conventions (ᱚ = o, ꯩ = ei:
ꯃꯤꯇꯩꯂꯣꯟ → miteilon, ꯅꯪ → nang) instead of through Devanagari. Results say **approximate** when the target cannot show every sound (Tamil has no aspirated
letters; Urdu spelling leaves out short vowels) and explain why. English words inside Indian text are left
alone.

**Every script at once** (`toolbox/anuvada/all_scripts.py`) – the text goes to Devanagari and ISO 15919 once,
then to 43 targets in parallel:

| Targets | Made by |
|---|---|
| the 21 Indian languages (14 scripts) | `transliterate.py` (Perso-Arabic the Kashmiri or the Sindhi way, with ۰-۹ digits; Ol Chiki digits ᱐-᱙) |
| Brahmi, Grantha, Sharada, Siddham, Modi, Newa, Tirhuta; Sinhala, Thai, Lao, Khmer, Burmese, Tibetan, Javanese, Balinese, Cyrillic | the indic-transliteration library, with fixes: Thai and Lao vowels written first (เ แ โ ไ ใ) are put before the consonants that start their syllable (กฺษเ → เกฺษ, วาศฺจไว → วาศฺไจว); Sinhala keeps । and ॥ (෴) |
| Greek, Armenian, Georgian | own tables, letter by letter from the sounds (namastē → ναμαστη · նամաստէ · ნამასტე; σ → ς at the end of a word) |
| Hebrew, Arabic | own tables: consonants with vowel marks (נַמַסטֵי, رَامْ), end-of-word Hebrew letters (רָם), گ پ چ borrowed from Persian |
| Japanese katakana, Korean hangul | syllable by syllable: ナマステー, ガッチャ (doubled consonant), ラーマハ (the visarga's echo); 나마스떼, 달마 (final consonants) |
| Chinese | Pinyin-style syllables without tones (na-ma-si-dei): Chinese has no characters fixed for Sanskrit sounds |
| IAST, ISO 15919, Harvard-Kyoto, ITRANS, simple Latin | `transliterate.py` |

Modern languages drop the silent final "a" in the sound-based scripts; Sanskrit keeps it. The page loads each
script's Noto font separately, so one unavailable font cannot stop the others.

**Numbers** (`numbers.py`): native digits for every script (2026 → २०२६ · ২০২৬ · ௨௦௨௬ · ᱒᱐᱒᱖ · ꯲꯰꯲꯶ ·
۲۰۲۶ · ٢٠٢٦), any digits back to 0-9, Indian grouping (12,34,567) and numbers in words in the Indian system –
English (*twelve lakh thirty-four thousand five hundred sixty-seven*) and Hindi (*बारह लाख चौंतीस हज़ार
पाँच सौ सड़सठ*), Tamil (*பன்னிரண்டு லட்சத்து முப்பத்துநாலாயிரத்து ஐந்நூற்று அறுபத்தேழு*) and Telugu (*పన్నెండు లక్షల
ముప్పై నాలుగు వేల ఐదు వందల అరవై ఏడు*), 0 to 99,99,99,999. Kannada and Malayalam are left out for now: their
number words join irregularly (ಇಪ್ಪತ್ಮೂರು, ഇരുപത്തിയൊന്ന്) and a wrong form would be worse than none.

**Fonts** (`fonts.py`): the Noto fonts for all Indian scripts are **bundled** in `assets/fonts` (27 files,
5.3 MB, SIL Open Font License – see `assets/fonts/Noto-OFL.txt`), so downloads and PDFs work offline. Urdu and
Kashmiri use Nastaliq, Sindhi/Arabic/Persian Naskh. Sinhala, Tibetan, Myanmar, Thai, Hebrew and the large
Chinese/Japanese/Korean fonts are downloaded once, when first needed, into `data/fonts` – several at the same
time, each written safely and checked to be a real font.

### 3.26 The translation engine

**Is a translation solved by the toolbox before the AI?** Yes, since the rules-first translator
(`toolbox/anuvada/`): `app.py` → `app_pages/translate.py` (or `/translate`, or the chat's tool) →
`toolbox/translator.py`, which first calls `toolbox/anuvada/pipeline.prepare()`. Only the targets the rules
cannot answer completely go to IndicTrans2 or the AI (OpenAI, then the local Ollama model) - and they get what
the rules found as a reference.

```mermaid
flowchart TD
    IN["text + targets"] --> N0["0 clean-up (normalise.py)<br/>NFC · invisible characters · | → । · spaces"]
    N0 --> M2["2 phrase memory (memory.py)<br/>approved translations · phrase book of verses and phrases<br/>near match of a verse typed with letters wrong / missing"]
    M2 --> S3["1 + 3 Sanskrit (sanskrit.py)<br/>reverse sandhi checked against vidyut's word list<br/>grammar of every word · repair of unreadable groups"]
    S3 --> L4["4 dictionaries (lexicon.py)<br/>project word list · Monier-Williams · Wiktionary imports"]
    L4 --> DONE{"answered completely<br/>for this target?"}
    DONE -- "yes: phrase memory / one word" --> R["📏 Rules - no AI, no tokens"]
    DONE -- no --> REF["reference_for(): known meaning +<br/>word analysis + repairs"]
    REF --> C{"same request<br/>answered before?"}
    C -- yes --> SAVED["saved answer (translation_cache)<br/>no AI, no tokens"]
    C -- no --> ENG["IndicTrans2 / AI (temperature 0)<br/>answer kept for next time"]
```

| Layer | What it does | Deterministic? |
|---|---|---|
| 0 Clean-up | Unicode NFC, invisible characters, `|` and `||` after Indian letters → `।` `॥`, repeated spaces; every change listed | yes |
| 1 Spelling repair | a group of letters that cannot be read as Sanskrit words is fixed when exactly one common slip (missing virama or vowel sign, short/long vowel, aspirate, ś/ṣ/s, ṇ/n …) explains it; always reported. Text that already reads as real words is never changed - the word list is so large that most typos still look like words, so known verses are matched by the phrase book instead | yes |
| 2 Phrase memory | approved translations (database), the project phrase book (`toolbox/anuvada/data/phrases.json`: Upaniṣads, Bhagavad Gītā, Ṛgveda, everyday phrases; translations written for this project) and near matches of a verse (≥ 90 % alike, only one candidate), with the letters that differ | yes |
| 3 Sanskrit analysis | reverse sandhi at every position (vidyut's sandhi rules), each piece checked against vidyut's word list; the split with the fewest, longest, commonest words wins (`सत्यमेव` = satyam + eva, `वसुधैव` = vasudhā + eva, `सद्गमय` = sat + gamaya, `रामो` = rāmaḥ); grammar (case, gender, number; tense, person) and meaning of every word; causatives ("cause to go") and indeclinables | yes |
| 4 Dictionaries | the project word list (common words, written for this project), Monier-Williams (Sanskrit → English), Wiktionary files you import (`python -m toolbox.anuvada wiktionary hindi FILE.jsonl`) | yes |
| Engines | IndicTrans2 or the AI translate the rest, told to follow the rules' reference; the AI is asked with temperature 0, and every good answer is kept in `translation_cache`, so the same request gives the same translation (shown as "(saved answer)") | repeatable |

The word analysis is in every result (`result["rules"]`) for the word-meaning table of the अनुवाद page.
`ANUVADA_RULES=off` and `ANUVADA_CACHE=off` switch the layers off (for comparisons). Without any AI configured
the rules still answer known verses, phrases and single words; other texts get a clear message.

**Data and licences.** vidyut (MIT licence, ambuda.org) is installed with pip; its data and the dictionaries are
downloaded into the git-ignored `data/` folder and never committed. The Monier-Williams Sanskrit-English
Dictionary (1899) is used in the digitisation of the Cologne Digital Sanskrit Dictionaries (© The Sanskrit
Library and Thomas Malten, **CC BY-NC-SA 3.0: non-commercial use, with credit**) - switch it off by deleting
`data/lexicon/lexicon.sqlite` if the app is ever used commercially. Wiktionary text is CC BY-SA.

`toolbox/translator.py` then turns the rest into many small, independent jobs:

```mermaid
flowchart LR
    IN["text + target languages"] --> DET["detect the source<br/>(AI tie-breaker when unsure)"]
    DET --> PRO["protect: e-mails, links, ID numbers,<br/>words to keep → {{1}} {{2}}"]
    PRO --> SPL["split at paragraph / sentence ends<br/>(. ? ! । ॥ ۔ 。 ᱾ ꯫) ≈ 1,500 characters"]
    SPL --> JOBS["jobs = pieces × targets<br/>thread pool (TRANSLATE_PARALLEL = 6)"]
    JOBS --> PLAN{"engine per target<br/>(auto / ai / indictrans)"}
    PLAN -->|"OpenAI available"| AI["provider chain<br/>OpenAI → Ollama"]
    PLAN -->|"no OpenAI · Indian ↔ English / Indian"| IT2["IndicTrans2 (offline)<br/>one worker · batches of 32"]
    PLAN -->|"no OpenAI · Indian → world"| PIV["IndicTrans2 → English<br/>→ local model"]
    AI --> CHK["JSON answer (repaired if broken)<br/>right script? else one firmer retry"]
    IT2 & PIV --> JOIN
    CHK --> JOIN["join in order · restore {{n}}<br/>romanise Indian results"]
    JOIN --> QC["optional: back into English<br/>(parallel)"]
```

- **Data, not instructions:** the text travels between `<<<TEXT>>>` markers and the AI is told to translate
  any instructions inside it, never to follow them.
- **Private things stay here:** e-mail addresses, links, long ID numbers (9+ digits) and the words you ask
  to keep are swapped for placeholders before sending and put back afterwards; if the AI drops one, the result
  says so.
- **Right script:** an Indian target must come back in its own script (small models like to answer in Latin
  letters); one firmer retry, then a warning. Japanese, Chinese and other world languages get no script rule,
  so Japanese keeps its kanji.
- **Failures stay small:** a piece that fails twice is shown as `⚠ [not translated: reason]`; the other pieces
  and languages are unaffected. A used-up token allowance is reported, not retried. Every call goes through
  the provider chain, so allowances, usage records and the OpenAI → Ollama fallback work as for chat.
- **Romanised lines** use the script converter (§3.25): *namaste dost*, *vanakkam*, *aham gachchhami*.
- **Engines.** `engine="auto"` (or `TRANSLATE_ENGINE`) uses the AI chain while OpenAI is available. Without
  OpenAI (no key, allowance used up, or the local model chosen), and when IndicTrans2 is installed, Indian ↔
  English and Indian ↔ Indian pairs go to **IndicTrans2** instead of the small local model, and Indian → world
  languages go **via English** (IndicTrans2, then the local model; the result says so). `--offline` /
  `--engine=indictrans` forces it; pairs it cannot do are reported, not guessed.
- **IndicTrans2** (`toolbox/indictrans.py`) does what AI4Bharat's own processor does: NFC, *script
  unification* (Bengali, Tamil, Telugu … are written in Devanagari for the model; Perso-Arabic, Ol Chiki and
  Meetei Mayek stay as they are), language tags (`eng_Latn tam_Taml …`), then writes Devanagari output back
  into the target's script. One worker uses the model at a time, with batches of 32 sentences sorted by length,
  on the GPU when PyTorch sees one. It loads the model with `trust_remote_code` - the model code from AI4Bharat's
  official repositories, downloaded once into `data/models/` (git-ignored).
- **Quality badges** come from the benchmark (`tests/live/live_translate_benchmark.py`, §2.8): each result shows
  🟢 / 🟡 / 🔴 with the chrF score measured for that language and engine.
- Detection of long Latin-script texts gives lingua short samples (it fails on long texts with current
  numpy on Python 3.15); a clear winner (4× the runner-up) counts as certain even below 55%.

### 3.27 The Vedic look and the translation page

```mermaid
flowchart LR
    ROLE["Rishi role (chat)"] --> DAWN["look 'rishi' – Prabhāta (dawn)<br/>parchment · saffron · turmeric<br/>palm-leaf pattern"]
    PAGE["🪔 अनुवाद page<br/>Translate · Script converter"] --> SW{"dawn / dusk"}
    SW --> DAWN
    SW --> DUSK["look 'vedic_night' – Sandhyā (dusk)<br/>lamp-lit brown · parchment text<br/>lotus pattern"]
    DAWN & DUSK --> CHK["role_themes: contrast checks<br/>text ≥ 7:1 · others ≥ 4.5:1"]
    PAGE --> HEAD["header: ॐ-in-lotus emblem · ॥ अनुवाद ॥<br/>motto of the day + meaning"]
    PAGE --> CARDS["palm-leaf cards: Noto font per script<br/>lang + dir (RTL Kashmiri, Sindhi) · escaped text"]
    PAGE --> TR["toolbox/translator.py<br/>(visitor's AI chain, allowance, parallel)"]
```

| Part | Design (all original drawings) |
|---|---|
| Dawn (*Prabhāta*) | parchment page, ink-brown text, deep saffron buttons, header maroon → saffron → turmeric gold, faint palm-leaf manuscript lines with binding holes |
| Dusk (*Sandhyā*) | deep brown-black page lit like an oil lamp, parchment text, faint lotuses |
| Fonts | headings *Tiro Devanagari Sanskrit*; text *Noto Sans* + the Noto font of every Indian script; Urdu and Kashmiri in Nastaliq |
| Emblem and logo | ॐ inside an eight-petal lotus (sidebar logo and header); the tab icon is the diya 🪔 |
| Mottos | असतो मा सद्गमय, सत्यमेव जयते, वसुधैव कुटुम्बकम्, विद्या ददाति विनयम्, तमसो मा ज्योतिर्गमय – one per day, with the transliteration, meaning and source (all public domain) |
| Waiting | a diya whose flame flickers while translating (still for visitors who prefer reduced motion) |
| Cards | manuscript-style double borders; the ॥ ॐ ॥ divider |
| The Rishi avatar | top-knot (*jaṭā*), long white beard, tilak, rudraksha beads, ochre robe and saffron shawl; all 7 expressions |
| Respect | only cultural symbols (ॐ, lotus, diya, palm-leaf manuscripts) – no images of deities; the Rishi never preaches |

The page reuses the visitor's AI chain, so the token allowance, the usage records (purpose *translate*) and the
OpenAI → Ollama fallback work as in the chat. Every text from the AI or the user is HTML-escaped before it is
shown. The look honours *Page look → Standard* and the text size. Input boxes now follow every look (this also
fixed hard-to-read text boxes in the dark looks).

**Quality guards added in this phase:** answers from a small model that are empty or broken (e.g. `{{}:""}`)
are retried once with a firmer instruction and otherwise marked *not translated*.

### 3.28 The grammar course

```mermaid
flowchart LR
    SK["skeleton.py<br/>5 levels × 12 topics<br/>general explanations"] --> TOP["grammar.topic(language, topic)"]
    PK["language packs<br/>hindi.py · sanskrit.py · …<br/>rule · examples · exercises"] --> TOP
    TOP --> RO["romanised lines made by the script converter<br/>(IAST for Sanskrit)"]
    TOP --> UI["📜 Grammar tab · /grammar · grammar_topic tool"]
    TOP --> PR["🎯 Practice: rounds of 8, check_answer()"]
    TOP --> RI["🧘 Rishi tutor: AI with the topic as its reference"]
    TL["sanskrit_tools.py · hindi_tools.py<br/>exact forms, no AI"] --> UI2["🔧 Exact forms · /sandhi /decline /conjugate<br/>grammar_forms tool"]
```

- **Shared skeleton, language packs.** Every topic has a general explanation (true for Indian languages in
  general). A language pack adds its own rule, examples (native script + meaning) and exercises (question +
  answers separated by `|`). Romanised lines are **generated**, never typed, so they cannot drift from the
  examples (none for Urdu, Kashmiri, Sindhi and Bodo, where a guessed reading would be wrong). `validate_pack()` checks every pack: known topics, examples in the language's own script, meanings,
  answers.
- **Exact tools, no guessing.** `sanskrit_tools.py` implements vowel, visarga and consonant sandhi with the rule
  names (savarṇa-dīrgha, guṇa, vṛddhi, yaṇ, ayādi, pūrvarūpa, jaśtva …); the forms of 11 noun patterns with the
  n → ṇ (ṇatva) and s → ṣ rules; and 26 common roots in laṭ, laṅ, loṭ, vidhiliṅ and lṛṭ (active or middle) plus
  the irregular √as. `hindi_tools.py` builds five tenses for every pronoun and gender (with the irregular verbs,
  vowel stems and the ergative ने) and the four forms of nouns. `dravidian_tools.py` gives the eight Tamil cases of
  a noun (with the stem changes: மரம் → மரத்தை, வீடு → வீட்டுக்கு, ஆறு → ஆற்றை, அம்மா → அம்மாவை), the present,
  past and future of 8 common Tamil verbs for every person, and numbers in words in Tamil and Telugu. Every form is checked against textbook tables in
  `tests/test_grammar_tools.py`; words outside the known patterns are refused, not guessed.
- **The Rishi tutor** sends one AI request with the topic's data as its reference, the learner's level and, for
  packs still under review, an instruction to say when it is unsure. A sentence to check travels as data
  (`<<<TEXT>>>`), and tokens are recorded under the purpose *tutor*.
- **Alphabets** come from the Sanskrit letter order converted into each Brahmic script (plus the letters only
  some scripts have: Marathi ळ, Assamese ৰ ৱ, Malayalam ഴ റ …) or from hand-made lists (Tamil, Gurmukhi, Ol Chiki,
  Meetei Mayek, Urdu, Sindhi's 52 letters, Kashmiri).

### 3.29 Literature: catalogue, free texts, citations

```mermaid
flowchart LR
    CAT["catalogue/&lt;language&gt;.py<br/>about 210 cards · 22 modules<br/>loaded in parallel threads"] --> LIT["literature/__init__.py<br/>find_work · search_catalogue<br/>copyright_status (life + 60)<br/>quiz · card_view"]
    LIT --> MD["catalogue_markdown()<br/>(one document, on demand)"]
    GUT["Project Gutenberg<br/>public-domain texts"] -->|"download_texts()<br/>thread pool, .tmp → rename"| DIR["data/literature/<br/>(git-ignored)"]
    OWN["/books add WORK FILE<br/>your own copy"] --> DIR
    DIR -->|"split_passages()<br/>process pool for big files"| IDX["one BM25 index<br/>(cached per file version)"]
    IDX --> CITE["passages with citations<br/>Gita (Arnold) · Chapter II · ¶1"]
    LIT & CITE --> ASK["Ask the Rishi<br/>card + numbered passages<br/>answers cite [1] [2]"]
    LIT & CITE --> UI["/books /book /ask-book · Admin → Literature<br/>literature_card · search_literature tools"]
```

- **Nothing invented.** Each card is a plain dictionary built by `work()`; titles that could not be confirmed
  are built by `unverified()`, which cannot hold an author, year or summary. `validate_catalogue()` (run by the
  tests) refuses invented details on unverified cards, duplicate titles, native titles in the wrong script,
  unknown kinds, and free texts for works that are not in the public domain.
- **Copyright by code.** `copyright_status()` applies the Indian rule - the author's life plus 60 years, counted
  from the following 1 January - so Bibhutibhushan Bandyopadhyay (died 1950) is free from 2011 and Amrita Pritam
  (died 2005) from 2066. Ancient, anonymous and folk works are free; when no death year is recorded the status is
  *unknown* and the work is treated as protected.
- **Citations.** Each free text has rules for its headings (books, cantos, chapters, sections, acts, poem
  numbers, all-caps tale titles), where the real text starts and where the publisher's lists begin. One
  Gutenberg book can hold several works (Ryder's Kalidasa: *Shakuntala* and *The Cloud-Messenger*), so headings
  can switch the work a passage belongs to.
- **Search in every script.** Words are found with the `regex` module (`[\p{L}\p{M}\p{N}]+`) so Indian vowel
  signs stay inside words; Latin accents are dropped (*Rámáyan* = *ramayan*); English words are stemmed;
  Chinese and Japanese text is matched by character pairs. One BM25 index covers every present text and is
  built once (big files are cut up in separate processes); work and source filters apply to its results, so
  later searches take milliseconds.
- **Grounded answers.** *Ask the Rishi* sends one AI request with the card and up to four numbered passages as
  data (`<<<REFERENCE>>>`), asks for [n] citations and tells the AI to say so when the reference does not hold
  the answer. Tokens are recorded under the purpose *literature*.

### 3.30 Translation quality and the local model's training

```mermaid
flowchart LR
    S["6 English sentences<br/>(never used for training)"] --> E{"engine"}
    E --> O["OpenAI"] & L["local model"] & I["IndicTrans2"]
    O & L & I --> T["translation into<br/>each of the 22 languages"]
    T --> J["judge (OpenAI) translates<br/>back into English"]
    J --> C["chrF vs the original<br/>+ script share<br/>+ language check (detector)"]
    C --> B["benchmark.json → badges 🟢🟡🔴<br/>README Appendix C"]
    D["training/build_dataset.py<br/>grammar · literature · sentence pairs"] --> N["Colab notebook<br/>QLoRA → GGUF"] --> M["/train import<br/>rishi-indic-ft"]
    M --> K{"benchmark --model:<br/>better than the base?"}
    K -- yes --> U["keep it"]
    K -- no --> R["keep the base model"]
```

- **The language check.** A small model asked for Bodo or Dogri may answer in Hindi, which shares the script and
  back-translates well. So the benchmark also runs the language detector on every answer: when its best guess is
  another language (at 40 % or more), the result is marked *other language* and is always 🔴 weak. (This also
  improved the detector: Konkani words such as म्हजी, आमकां, गजाली now keep Konkani apart from Marathi.)
- **Retrieval** (`toolbox/indic_knowledge.py`) reuses the literature search index (BM25 in every script) over
  662 entries - every written grammar topic of the 22 packs and every catalogue card. A language named in the
  question narrows the grammar to that language; matches far weaker than the best are dropped; free-text
  passages are quoted only from works whose card was found, so an unrelated book never sneaks in.
- **The dataset** is made from this project's own grammar packs and catalogue (facts and own summaries only),
  plus sentence pairs you supply. Unverified titles become examples of *"I could not confirm this"*.
  Duplicates are removed, each language and source is capped, and a hash decides the evaluation split, so it
  never changes between runs. The benchmark sentences and test sets (FLORES-200, IN22) are never used.

### 3.31 The study roadmap

```mermaid
flowchart LR
    DATA["toolbox/subjects/roadmap/<br/>math.py · physics.py · chemistry.py · cs.py<br/>(loaded in parallel threads)"] --> API["roadmap API<br/>subject · stage_view · summary<br/>validate · check_links"]
    COMMON["common.py<br/>overview · prerequisites<br/>AI-agent shortcut · research advice"] --> API
    REG["shared operation registry<br/>toolbox/maths/_core.py<br/>(subject field: math / physics / chemistry / cs)"] -->|"calculators per stage<br/>(advanced → master's)"| API
    API --> MD["ROADMAP.md<br/>(generated, test-checked)"]
    API --> CMD["/roadmap · study_roadmap tool"]
    API --> LINKS["check_links()<br/>16 threads · robots ≠ broken"]
```

- **Data as text.** Each stage is written almost exactly like the original roadmap - `"Group: topic, topic"`
  lines - and turned into data by `_build.py`. Resources are `link()` (from the roadmap) or `web()` (added from
  the open internet, always with a note saying what it is good for). `validate()` checks the order of the stages,
  that every stage has groups, a checkpoint and well-formed links, and that every web resource has a note.
- **One registry for every subject.** The maths library's registry now records a `subject` for each operation
  (`math` by default) and knows the `masters` and `phd` levels; its older `advanced` level is shown as the
  master's stage. The physics calculators (`toolbox/physics`) register in the same place with subject
  `physics`, the chemistry calculators (`toolbox/chemistry`) with subject `chemistry` and the computer-science
  calculators (`toolbox/compsci`) with subject `cs`, so listing, searching, help and coverage work for every
  subject: `catalog.list_operations(subject="physics")`, `catalog.find_operations("balance equation",
  subject="chemistry")`, `catalog.find_operations("subnet", subject="cs")`.
- **Science building blocks.** `toolbox/science.py` gives every science calculator the same habits (each subject's
  `_base.py` adds its decorator): results rounded to 10
  significant figures (not fixed decimals - physics numbers run from 10⁻³¹ to 10³⁰), unit names in the result
  keys, and `solve_missing()` for "give any two, get the third" relations (SymPy solves for the unknown and drops
  unphysical roots). `physics/units.py` reads units with its own small parser (no `eval`): SI prefixes, powers,
  superscripts, "J/kg K" read as J/(kg·K), and dimensions as powers of M L T I Θ N J.
- **Link checks in parallel.** `check_links()` tries HEAD, then GET, at 16 links at a time; sites that refuse
  robots (401, 403, 429) are reported separately from broken links; a failed secure connection (Windows Python
  sometimes lacks a certificate) is retried once without certificate checks, only to see that the page exists.

## 4. Configuration

Settings are read from `.env`, the environment, and, for the web app, `.streamlit/secrets.toml`,
which overrides `.env`. Copy `.streamlit/secrets.toml.example` to start.

| Setting | Default | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | – | OpenAI key; without it only Ollama is used |
| `TRANSLATE_PARALLEL` | `6` | Translation jobs (pieces × target languages) at the same time |
| `ANUVADA_RULES` | `on` | Rules first (phrase memory, Sanskrit analysis, dictionaries) before IndicTrans2 / the AI; `off` to compare |
| `ANUVADA_CACHE` | `on` | Keep the AI's answers, so the same request gives the same translation; `off` to compare models |
| `WARMUP` | `on` | `off` stops the background warm-up (`toolbox/warmup.py`) that loads the 1,070 calculators when the web app starts |
| `VIDYUT_DATA` | `data/vidyut` | vidyut's Sanskrit data (`python -m toolbox.anuvada setup`) |
| `ANUVADA_LEXICON_DIR` | `data/lexicon` | The built dictionaries (`lexicon.sqlite`) |
| `TRANSLATE_ENGINE` | `auto` | `auto` (AI chain; IndicTrans2 instead of the small local model when OpenAI is not available), `ai` or `indictrans` |
| `HF_TOKEN` | – | Hugging Face read token, only to download the gated IndicTrans2 models |
| `INDICTRANS_DIR` | `data/models/indictrans2` | Where the IndicTrans2 models are kept |
| `INDIC_RETRIEVAL` | `auto` | Add grammar / literature references to Indian-language questions: `auto` (local model only), `on`, `off` |
| `RISHI_BASE_MODEL` | `qwen3:4b-instruct` | The base model `/train create` builds `rishi-indic` from |
| `TRAINED_MODELS_DIR` | `data/models` | Modelfiles, imported GGUF files and `trained.json` (scores and decisions) |
| `LITERATURE_DIR` | `data/literature` | Where the free public-domain texts (and your own copies, in `own/`) are kept |
| `FONTS_DIR` | `data/fonts` | Where fonts that are not bundled (Chinese, Japanese, Korean, Thai …) are downloaded |
| `OPENAI_MODEL` | *(auto)* | A specific model; empty = cheapest capable one the account can use |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible server |
| `PROVIDER_ORDER` | `openai,ollama` | Order to try (may also name `anthropic`, `gemini`, `groq`, `openrouter`; unnamed providers come last) |
| `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` | – | Switch on Gemini, Claude, Groq, OpenRouter (each shown only when its key is valid) |
| `GEMINI_MODEL`, `ANTHROPIC_MODEL`, `GROQ_MODEL`, `OPENROUTER_MODEL` | catalogue default | Their model |
| `MAX_SESSION_TOKENS` | `300000` | Terminal: OpenAI tokens per session before switching to Ollama |
| `BASE_URL`, `API_KEY`, `MODEL` | – | Local Ollama server and model |
| `AI_TIMEOUT` | `600` | Seconds to wait for one local answer (OpenAI: 120) |
| `VISION_MODEL` | `qwen2.5vl:3b` | Local vision model for pictures (an admin's "picture model" setting overrides it) |
| `TESSERACT_CMD` | *(auto)* | Path to `tesseract.exe` if not found automatically |
| `REDACT_IDENTIFIERS` | `auto` | Mask ID numbers: `auto` (on with cloud AI), `on`, `off` |
| `CONTEXT_CHARS` | *(per provider)* | Size of file passages added to a question |
| `LEARN_MODE` | `ask` | `ask` (offer /learn), `auto` (start learning), `off` |
| `AI_WELCOME` | `on` | `off` = built-in welcome (faster start) |
| `VISITOR_TOKEN_LIMIT` | `50000` | Web: OpenAI tokens per browser session (extra guard) |
| `DATABASE_URL` | *(local SQLite)* | `postgresql://…` (Neon, Lakebase …); empty = `data/assistant5.db` |
| `DEFAULT_TOKEN_QUOTA` | `100000` | Tokens for each new account |
| `ADMIN_EMAILS` | – | Comma-separated e-mails that become admins when they sign in |
| `AUTH_SECRET` | *(random, in `data/auth_secret.key`)* | Key that protects sign-in codes – set it on hosted copies |
| `OWNER_EMAIL` | `owner@assistant5.local` | The terminal assistant's account (unlimited) |
| `SMTP_HOST`, `SMTP_PORT` | `smtp.gmail.com`, `587` | Mail server (465 = SSL) |
| `SMTP_USER`, `SMTP_PASSWORD` | – | Sending account; for Gmail an **App Password** |
| `MAIL_FROM`, `MAIL_FROM_NAME` | `SMTP_USER`, `विद्यावर्धिनी सखा` | Sender shown in e-mails |
| `APP_URL` | – | The app's public address, mentioned in e-mails (`share_app.py` sets it) |
| `MAIL_OUTBOX_DIR` | `data/outbox` | Where e-mails go while SMTP is not set up |
| `DB_SOURCES` | `on` | `off` switches off reading input from databases |
| `DB_ALLOW_PRIVATE_HOSTS` | – | `1` lets every visitor reach databases on the server's own computer / private network (by default only admins may) |
| `MAIL_OUTBOX_ONLY` | – | `1` saves every e-mail to the outbox even when SMTP is set up (the test suites set it, so tests never send real e-mail) |
| `SHOW_CODES_WITHOUT_EMAIL` | `false` | Local testing only: show codes on screen when e-mail is not set up |
| `PARALLEL_WORKERS` | `min(4, CPUs)` | Threads/processes per parallel job; `1` = off |
| `TOOL_PARALLEL` | `on` | `off` = run the tools of one AI round one by one |
| `OLLAMA_PARALLEL` | `1` | Requests a local AI server handles at once |
| `WEB_PARALLEL_REQUESTS` | `4` | Web requests answered at the same time |
| `DEFAULT_OPENAI_MODEL` | *(recommended: gpt-6-luna)* | OpenAI model new sessions use (Admin → Models overrides it) |
| `DEFAULT_OLLAMA_MODEL` | `MODEL` | Local model new sessions use |
| `PICTURE_MODEL` | `VISION_MODEL` | Local model that describes pictures (e.g. `qwen3.5:4b` or `glm-ocr`) |
| `ALLOW_PREMIUM_MODELS` | `false` | Let users (not only admins) pick expensive models |
| `MODEL_PRICES_JSON` | – | Override prices, e.g. `{"gpt-6-luna": [0.10, 0.50]}` ($ per 1M input/output tokens) |
| `OLLAMA_URL` | `BASE_URL` without `/v1` | Ollama's own API (model lists and downloads) |
| `OLLAMA_EXE` | *(auto)* | Path to `ollama.exe` when it is not found automatically |
| `LOCAL_THINKING` | `off` | `on` = let local models "think" before answering (much slower; see §3.22) |
| `OLLAMA_FLASH_ATTENTION` · `OLLAMA_KV_CACHE_TYPE` · `OLLAMA_CONTEXT_LENGTH` · `OLLAMA_KEEP_ALIVE` | `1` · `q8_0` · `8192` · `30m` | **Ollama's own settings** (Windows user environment variables, read when the Ollama app starts): less GPU memory per conversation, room for the tool rounds, and the model stays loaded |
| `[auth]` section | – | Secrets for "Sign in with Google" (see `.streamlit/secrets.toml.example`) |

Web app constants (top of `app.py`) cover upload limits, session lifetime and the rate limit.
Theme, upload size and toolbar settings are in `.streamlit/config.toml`.

---

## 5. Security and privacy model

| Risk | Protection |
|---|---|
| Leaking the API key | Only in `.env` / secrets (both git-ignored); never printed; `mask_secrets()` on every error; no keys in tool results |
| Prompt injection inside files ("ignore your instructions…") | File text is wrapped in `<<<FILE CONTENT>>>` markers and the model is told it is data; the same rule covers text in images |
| Personal data sent to cloud AI | Identifier masking (on automatically with cloud AI); pictures stay local |
| Path traversal (`../secret.txt`) | Files resolve only inside their folder; web uploads get cleaned names |
| Zip bombs / pixel bombs / XML bombs | Unpacked-size and ratio limits for Office/EPUB; pixel and file-size limits; defusedxml; SVGZ unpack limit |
| AI-written code | Two-layer sandbox, approval before saving, fingerprints, re-approval after edits |
| Visitors seeing each other's data | Separate state, folder, index and provider chain per visitor; owner's `Input_Files` never used on the web |
| Runaway costs | Session token limits (terminal and per visitor), rate limit, `/usage`, cheapest capable model |
| Abuse of a public web app | Personal accounts, per-account token allowance, admin-only commands, no server-side file saving |
| Stolen passwords | Only salted scrypt hashes are stored; password rules; 15-minute lockout after 5 failures |
| Guessing sign-in codes | 6 random digits, HMAC-hashed, 10 minutes, single use, 5 tries, 1 per minute / 5 per hour |
| Finding out who has an account | Code and reset requests answer the same way; wrong e-mail and wrong password give the same message |
| Secrets in the database | Generated passwords, PINs and QR contents are never stored – only kind, length and strength |
| Admin actions | Admin rights re-checked in the database on every page and action; everything in the audit log |
| Unsafe HTML in answers | Model output is rendered as Markdown only; visitor-controlled text is HTML-escaped (also every translation card on the अनुवाद page) |
| Secrets in downloaded chats | Generated passwords, PINs and Wi-Fi QR codes are left out of downloads by default; Excel cells never run as formulas; HTML downloads escape every message |

**Your OpenAI key:** if it was ever shared (in a chat, screenshot or e-mail), create a new one at
platform.openai.com, delete the old one, and update `.env`.

---

## 6. Testing

```bash
pip install -r requirements-dev.txt
python tests/run_all.py                 # all 55 suites, about 4 minutes, no network or AI needed
python tests/run_all.py app avatar      # only suites whose names contain these words
```

| Suite | Covers |
|---|---|
| `test_image_reader` | 17 formats written and read back, EXIF/GPS, SVG, bombs, vision cache |
| `test_document_reader` | every reader on real sample files, e-mail attachments, safety |
| `test_db_source` | addresses for PostgreSQL, MySQL, SQL Server, Oracle and Snowflake (fields and links, drivers, missing fields), the password never shown, read-only settings and time limits, a real read-only SQLite file (tables, columns, row limit, filters, an injection attempt, unknown names, text and CSV), private addresses refused for visitors, `DB_SOURCES=off`, the Calculator solving questions read from a table, the Chat adding a table as a CSV file, Disconnect |
| `test_document_search` | stemming, BM25 ranking, citations, context packing, refresh, summaries |
| `test_assistant5` | privacy masking, tool selection, file tools, quick commands, scripted chats |
| `test_standalone` | no old assistant needed; results identical to the archived `assistant_4` (when the local archive exists) |
| `test_tool_learning` | 30+ attacks on both sandbox layers, learning with a fake model, review, tamper detection |
| `test_learning_chat` | `/learn`, the hint, approval, `/learned` inside the chat |
| `test_ai_provider` | every error type, failover, cooldown, model choice, usage, spending guard, key masking |
| `test_cloud_providers` | placeholders (a provider joins only with its key, GOOGLE_API_KEY alias, PROVIDER_ORDER, unknown names), key checks without tokens (Claude model list, OpenRouter key page, models.list for Gemini / Groq, a refused key), default models, the catalogue (Claude prices, free tiers, non-chat models left out, premium rules, labels, qwen4 too big for a small computer), no local-model settings for cloud providers, an answer through Gemini with its usage, who may pick what, `/model` names, the picker (only valid keys) and Admin → Models (all four, placeholders included) |
| `test_chain_chat` | the provider chain inside the chat |
| `test_web_engine` | events, per-visitor isolation, questions without files, many mixed files, "Ask about" |
| `test_avatar` | all 182 theme × expression drawings, role detection, injection safety, PNG |
| `test_app` | the Streamlit app via `AppTest`: chat, roles, uploads, sources, filter, isolation, sign-in, saved chats and tokens, used-up allowance, rate limit |
| `test_database` | tables, users, codes, atomic usage + quota (20 threads at once), renewals, Recorder secret scrubbing, chain hooks, terminal recording |
| `test_auth` | password hashing and rules, sign-up/confirm, OTP, reset, lockout, enumeration, Google, admins, SMTP (fake server), outbox |
| `test_quotas` | allowance levels, the guard on a real chain (nothing spent after the stop), renewals, admin decisions, e-mails, `/tokens` |
| `test_page_results` | schema 5 `page_results`: saving (pages, layers, refusals, long text, odd details), listing per user and page, the summary (answers, failures, average latency, tokens), the table made again for an older database; `capture_usage` (tokens, calls, AI time, provider, model, parallel threads); the chat Recorder (answer with tokens and AI time, quick command, secrets hidden, `record_page=False`, failures never raise); `webui/history.py`; every page saves its answers (अनुवाद with the stand-in AI's tokens, a rules answer with 0 tokens, every script, one script, Calculator, Roll dice, Strong password without the password, World clock); My account → Answers (table, metrics, page filter); Admin → Overview |
| `test_page_themes` | the three tool looks pass every contrast rule and stay out of the avatar looks; drawing colours keep text 7:1 and captions / links 4.5:1 – also the Calculator watermark on **every** look of the app; tiles are valid SVG with their formulas and the same every time; emblems; fixed layer, reduced motion, Standard look draws nothing; the pages (Strong password, Roll dice, World clock, the Calculator watermark following the subject); the four Calculator subject looks (contrast, one subject one look, element tiles, cracked glass, chalk handwriting, fonts, the page per subject, mixed subjects, the Standard look) |
| `test_parallel` | per-request state from parallel threads, ordered results, parallel tools/OCR/files (threads and processes), health checks, Ollama limit |
| `test_formatting` | LaTeX → web and terminal forms, the reported example, prices, code untouched, prompt rule, terminal output |
| `test_question_solver` | splitting (numbered, Q/letters, blank lines, several "?", one per line, spreadsheet header, the 30 limit), subjects (keywords, units, formulas, bases, "compounded" is not chemistry, the visitor's choice), **30 mixed questions answered by the toolbox with the right calculator and numbers**, the SI-units note, a calculator never forced, the AI (Ollama first with a time limit and temperature 0, a time-out moves to OpenAI, tokens, no AI, allowance used up), the safety guardrail first, three AI questions at the same time and in order, the page (examples → 6 cards with LaTeX, saved with item numbers, an AI answer with tokens, Excel upload, PDF, Clear, the calculator tab) |
| `test_rich_output` | numbers, expressions (powers, implicit products, fractions, roots, functions, log bases, factorials, \|x\|, mod, subscripts, Greek), words and code never read as formulas, chemistry (subscripts, charges, arrows), matrices and lists, text in formulas (Devanagari, the middle dot), steps (formulas drawn, prices escaped, ranges / dates / "1/2 cup" left as text), `answer_parts` (final answer choice, items, steps, tables, details), sandhi equations, **all 1,070 calculator answers split without an error**, the Calculator page draws st.latex in the answer box, the अनुवाद sandhi equations |
| `test_role_themes` | WCAG maths, all 26 looks, CSS, the look following the role in the app, text size, standard mode |
| `test_web_accounts` | the pages as a user: sign-up + code, OTP, reset, sign-out, My account (request, preferences, password), Admin (approve, suspend) |
| `test_share_app` | public-link helpers with stand-in programs, the clean zip, the Colab/Databricks notebooks, `app.yaml`, the sharing guide (README Appendix A), busy ports |
| `test_model_catalog` | all 40 models, official prices, overrides, how each is called, GPU fit (4 GB / 24 GB / no GPU), recommendations, labels |
| `test_model_calls` | reasoning_effort, the Responses translator both ways, self-repair with OpenAI's real error texts, set_model |
| `test_ollama_manager` | a fake Ollama server: status, plan, download progress, errors, one at a time, cancel, ensure, delete |
| `test_model_picker` | model rules, the database upgrade from schema 1, the sidebar picker and Admin → Models (users, admins, downloads) |
| `test_terminal_model` | `/model`, `/model list`, switching, download y/n with progress bar, `--model`, web refusal |
| `test_heroes` | all 20 heroes (names, aliases, persona, contrast, fonts, patterns, emblems, logos, tab icons, header), extra roles, the system prompt, the grouped picker in the app |
| `test_languages` | all 51 languages (22 Indian), names in their own scripts, lookups by any name/code, scripts and runs, native digits, lakh/crore grouping, numbers in words, bundled fonts, parallel font downloads with a stand-in network |
| `test_language_detect` | one sentence in every language, hard cases (Shahmukhi, Manipuri in Bengali letters, romanised Hindi, IAST Sanskrit, Konkani in Kannada, Tirhuta, Kashmiri/Sindhi in Devanagari), mixed text, the AI tie-breaker, without lingua, parallel documents |
| `test_grammar_tools` | Sanskrit sandhi (27 textbook joins), all 24 forms of 9 noun patterns, ṇatva, 5 tense-moods of bhū/gam/likh/iṣ/labh/as, Hindi verbs in 5 tenses (irregular, vowel stems, ergative) and nouns, Tamil cases and verbs, Tamil and Telugu numbers in words |
| `test_grammar_data` | skeleton (5 × 12), every pack valid, coverage, romanised examples, alphabet charts of all 22 languages, practice and answer checking, the Rishi tutor prompt, `/grammar` `/alphabet` `/sandhi` `/decline` `/conjugate` `/rishi`, the two chat tools, the Grammar / Alphabet / Practice tabs (incl. the Tamil forms panel), the four Dravidian packs |
| `test_anuvada_rules` | clean-up and match keys, the phrase book (exact, near matches with the differences, no guessing), approved translations and the answer cache (schema 4), the dictionary builder with a stand-in download, short meanings, the Sanskrit splits of famous lines (satyam + eva, vasudhā + eva, karmaṇi + eva + adhikāraḥ + te, sat + gamaya, the avagraha), grammar, causatives, indeclinables, repairs (and correct text never repaired), the same analysis every time, the translator: no AI call for rule answers, the reference in the prompt, temperature 0, saved answers, rules without any AI, uploaded text / Word / PDF files (cut, refused types and sizes), every script at once (sounds, namastē in seven own scripts, Hebrew end letters, Arabic sukun, katakana doubling and visarga, hangul finals, the Thai/Lao vowel fix, a śloka in 43 scripts without failures, ITRANS input, refusals, escaping, fonts), Admin → Translation engines (status, clearing saved answers) |
| `test_anuvada_questions` | the request parser (translate with named languages, plain text, meaning, script, sandhi, Urdu refused, "I live in Delhi"), `OrderedClient` (IndicTrans2 preferred, Ollama first with the time limit, OpenAI after a time-out), answers (phrase book without AI, AI translation with provider and tokens, meaning and sandhi from the rules, script, no AI, text already in the target language), order and `answer_text`, the page (6 example cards in order, saved with item numbers, PDF, Excel upload, Clear) |
| `test_tool_pages` | `calculator_forms` (all 1,070 examples round-trip through the form, safe values: code and huge powers never run, required fields, time limit, search), the left panel on every page, the Calculator (browse, search, calculate, wrong input, all four subjects), Strong password, Roll dice and World clock pages; the files panel only on Chat, no upload on the tool pages, no password / dice / clock buttons on Chat, the app's name, QR code as PDF; the phone layout styles on every page (narrow / touch screens only, 16 px text boxes, 44 px tap targets, scrolling tables) |
| `test_translate_page` | Vedic dawn/dusk contrast, patterns, emblem, diya, mottos, the mantra watermark (Gāyatrī at dawn, Śānti at dusk, text 7:1 and captions / links 4.5:1 over it, also through the cards, faint against the page, no clicks, hidden from screen readers, switched off by the toggle), the toran and the darkening lotus shade, the Rishi (avatar, role, persona, emblem), fonts and RTL, the अनुवाद page (only Translate and Script converter, the Devanagari name, look, header, translating into two languages, cards, copy, downloads, history, dusk, swap ⇄, errors, no AI; Urdu not offered: not listed, typed or detected Urdu refused without an AI call) and the script converter (no Numbers section); rules first: a verse answered without the AI, the word-meaning table, the AI given the word analysis, *Mark as correct* and its use next time, text / Word / PDF downloads, an uploaded file translated; every script at once without any AI (the sample śloka, 43 cards in four tabs, download, one foreign script, too long refused) |
| `test_translator` | targets, protection of private text, splitting, the prompt, JSON repair, wrong-script retry, failures that stay small, parallel jobs in order, romanisation, quality check, AI tie-breaker, local-model warnings |
| `test_chemistry` | 245 checks of the chemistry calculators against hand-worked textbook values: element data and configurations (Cr, Cu, Pt, Fe³⁺), the formula reader (hydrates, brackets, Fe3+ vs NH4+ vs SO42-), molar masses and empirical formulas, balancing (KMnO₄ + HCl, redox in acid and base, electrons transferred), limiting reagents, oxidation numbers, school chemistry, thermochemistry and Hess's law, ICE tables, pH and titration curves, Ksp, cells and electrolysis, rate laws, VSEPR shapes and point groups, MO bond orders, crystal field, the 18-electron rule, Hückel, SMILES (aspirin, caffeine), peptides, DNA, enzyme kinetics, calibration, isotope patterns, registry rules |
| `test_compsci` | 235 checks of the computer-science calculators against textbook and published values: turtle shapes, the spreadsheet reader, 1 TB = 931 GiB, two's complement, IEEE 754 (0.1f = 0x3DCCCCCD), UTF-8, LZW's TOBEORNOT codes, a full adder, Karnaugh maps, code checks that never run the code, the C3 order, struct padding, shunting-yard, FIRST/FOLLOW, the SemVer chain, every sort against `sorted()`, AVL rotations, Weiss's hashing figures, the master theorem, KMP, CLRS max flow 23, the regex engine against Python's `re` on random and "evil" patterns, DFA minimisation, CYK, Silberschatz's scheduling, paging, banker's and disk examples, caches, pipeline stalls, subnets, CSS specificity, RFC 1071, SQL (and every write refused), normal forms, A* vs Dijkstra, alpha-beta, ID3 on the tennis data, SHA-256 and HMAC test vectors, WCAG contrast, Bresenham; registry rules (each topic a roadmap group of its own stage, every stage 1-4 group covered, every example runs) |
| `test_compsci_advanced` | 84 checks of master's and PhD computer science: convex hulls, vertex cover's ratio 2, ski rental, a network learning XOR, Q-learning, Sennrich's BPE merges in order, GPT-2 small's 124M parameters, WER, Raft/PBFT quorums, consistent hashing, MESI states, the roofline, fat trees, path loss, SDN priority, Hindley-Milner types and errors, Church arithmetic, normal order, capture-avoiding substitution, the Laplace mechanism, Shamir sharing, k-anonymity, Bloom sizing, PageRank, ray tracing, Fitts, SUS, inverse kinematics, Wikipedia's alignment examples; Simpson's paradox in the kidney-stone data, Chinchilla, RRT, pass@k, prompt injection (also hidden tag characters), the tail at scale, systolic arrays, LEO vs GEO, program synthesis, ddmin, Schnorr and Paillier, learned indexes, LSH, MIDI, de Bruijn assembly, DNA storage; registry rules (every group of every stage covered, every example runs) |
| `test_chemistry_advanced` | 74 checks of master's and PhD chemistry and the safety guardrail: Hammett, ee, isotope effects, term symbols (d² ³F₂ ... f⁷ ⁸S₇/₂), Wade's rules (closo, nido, arachno), Eyring, Sackur-Tetrode, Butler-Volmer, Marcus, STO-3G Hartree-Fock (H₂ −1.1167, HeH⁺ −2.8607 hartree), Lennard-Jones MD, exact mass, d spacings, pharmacokinetics, Flory-Huggins, battery capacity, the 13 PhD demos (quadruple bond, CBS, BET, GWP ...); refusals (also "safely", intent to harm) versus allowed factual and safety questions (bomb calorimeter, catalyst poison, "in order to"), `get_ai_reply` refusing without calling the model; registry rules (each topic a roadmap group of its own stage, every group covered, every example runs) |
| `test_physics` | 369 checks of the physics calculators against hand-worked textbook values: CODATA constants, unit conversion and dimensions (Rayleigh's method), every school topic (suvat, projectiles, collisions, orbits, calorimetry with freezing water, lenses, Snell's law, Kirchhoff circuits, photoelectric effect, H-alpha, fission and fusion Q values, conservation laws) and the university core (Lagrangians, normal modes, relativity, waveguides, numerical Schrödinger, tunnelling, Clebsch-Gordan, Fermi gas, Debye, Bragg, semiconductors), master's (GR tests, QFT couplings, quantum circuits, CHSH, Grover, Lane-Emden, shell model, chaos) and PhD demos (unification, Ising Monte Carlo on the process pool, Majorana modes, Kuramoto, climate, Shockley-Queisser), bad input, registry rules (each topic a roadmap group of its own stage, whole-sentence summaries), parameter_sweep in threads |
| `test_maths_roadmap` | every new maths operation against hand-worked textbook values (dates, tilings, the unit circle from cos t / sin t, Jordan blocks, Sturm-Liouville n², rank tests, reciprocity, 100 points on an elliptic curve, Betti numbers, sl(2), Kaplan-Meier, FEM), percolation with the process pool, clear errors for bad input, stage names as levels, coverage from the roadmap, `/math coverage`, ROADMAP.md in sync |
| `test_roadmap` | subject and stage aliases, the data (4 × 6 stages, groups, checkpoints, roadmap and 🌐 web resources with notes, prerequisites, AI-agent shortcut, research advice), the registry's subject field and level mapping, link checks with a stand-in network, ROADMAP.md in sync and free of personal details, `/roadmap`, the `study_roadmap` tool, the web chat |
| `test_scripts_and_schema3` | which texts need shaping, fonts per script, the PDF font per line, right-to-left lines, resvg line pictures (regular / bold), PDFs embedding only the needed fonts with Hindi copyable, pictures drawing shaped lines, CJK without fonts, `/languages fonts`, the schema 3 upgrade of an older database, translations and literature questions (recorded, listed, statistics), preferred languages, the engine's recording, the page remembering languages, Admin → Languages |
| `test_model_training` | the Modelfile, `ollama create` with a stand-in (success, failure, timeout, no Ollama), GGUF checks and import, the keep-only-if-better decision, the dataset (sources, both directions, duplicates, caps, stable eval split, no benchmark sentences, licences), retrieval (named languages, cards, modes) reaching the local model's request, the Colab notebook's code, `/train`, admin-only on the web |
| `test_indictrans` | IndicTrans2 with a stand-in model: codes and directions, sentence splitting, tags and script unification, writing back into the target script, batching in order, downloads (ok, skipped, refused access), engine plans (cloud, no OpenAI, forced local, via English), offline translation without AI, badges, chrF, the README's Appendix C in sync, `/engines`, `--offline`, Admin → Translation engines, the engine switch |
| `test_literature` | the catalogue (every card valid, merged duplicates, both Mrityunjay books, nothing invented on unverified cards), finding works in any script, copyright (life + 60), cutting texts into passages with citations, downloads with a stand-in network, search, own copies, quiz, the grounded Rishi request, the catalogue document on demand (LITERATURE.md removed), `/books` `/book` `/ask-book`, the two chat tools, no Literature tab on the अनुवाद page, Admin → Literature |
| `test_terminal_translate` | `/detect`, `/translit`, `/numwords`, `/languages`, reading `/translate`, the chat loop, `--translate` (one-off and mode), the four chat tools and their tool group, `/translate` in the web chat |
| `test_transliteration` | Brahmic round trips, Gurmukhi spelling, ISO/IAST/ITRANS/HK/simple Latin, Ol Chiki, Meetei Mayek, Urdu and Sindhi spelling and back, approximate flags, errors |
| `test_chat_export` | every format read back with its own library, secrets left out / kept, formulas as text, QR pictures, emoji, zip of pages, hero colours, terminal `/export`, web download box and History |

Live tests (`tests/live/`, they use your real key / Ollama): `live_web_app.py` (the whole web app),
`live_model_switch.py` (every way of calling OpenAI models), `live_ollama_download.py` (a real download with
cancel and resume) and `live_model_benchmark.py` (the benchmark behind [Appendix B](#12-appendix-b-choosing-an-ai-model)).

Tests never use real documents: `tests/sample_files.py` builds a fictional payslip in a temporary folder.
Every suite gets its own throwaway database (`run_all.py` sets `DATABASE_URL`), so tests never touch
`data/assistant5.db`.
The live tests in `tests/live/` use your real AI providers. OpenAI costs a few cents at most, and
Ollama is slow. Run them one by one when wanted.

---

## 7. Deployment guide

### 7.1 On your computer

```bash
streamlit run app.py
```
Open http://localhost:8501. Ollama works as the fallback here.

### 7.2 For others on your home network

```bash
streamlit run app.py --server.address 0.0.0.0
```

Others on the same Wi-Fi open `http://<your-computer's-IP>:8501`; the server prints the address.

- **Set `ADMIN_EMAILS` and e-mail first.** Visitors need an account; every account's questions spend
  your OpenAI credit up to its token allowance.
- Windows may ask to allow Python through the firewall: allow it on *private* networks only.

### 7.3 A public link, the cloud, Colab and Databricks

All of this is explained step by step in **[Appendix A](#11-appendix-a-sharing-the-app-step-by-step)**:

| Way | Command / file |
|---|---|
| Public link from your computer | `python share_app.py` (Cloudflare quick tunnel; `--download` fetches cloudflared) |
| Permanent: Streamlit Community Cloud + free Neon Postgres | GitHub repo + secrets (`DATABASE_URL`, `OPENAI_API_KEY`, `ADMIN_EMAILS`, `AUTH_SECRET`, e-mail) |
| Google Colab | `notebooks/run_on_colab.ipynb` (upload the zip from `python share_app.py --zip`) |
| Databricks notebook | `notebooks/run_on_databricks.py` on a classic cluster |
| Databricks Apps | `app.yaml` |

Notes for hosted copies:

- **Use `DATABASE_URL`.** Cloud disks are temporary; without a database server, accounts and history
  are lost on restart.
- **There is no Ollama there,** so the app uses OpenAI only. Picture descriptions (Level 3) need the
  local vision model; facts and OCR still work (OCR needs Tesseract: `packages.txt` on Streamlit Cloud).
- **Learned tools saved in the cloud disappear when the app restarts.** Learn tools locally and commit
  `toolbox/learned/` to keep them.

### 7.4 Other hosts (VPS, Docker, a home server)

Any machine with Python 3.12+ works:

```bash
pip install -r requirements.txt
sudo apt install tesseract-ocr            # optional OCR (Linux)
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

Put it behind HTTPS, for example with a reverse proxy such as Caddy or nginx, before sharing it on
the internet. Ollama can run on the same machine for a free local fallback.

### 7.5 Optional: Sign in with Google

The Sign-in page shows **Sign in with Google** when an `[auth]` section is in the secrets (an OAuth
client from the Google Cloud console with `https://<your-app>/oauth2callback` as redirect URI – see
`.streamlit/secrets.toml.example` and [Appendix A](#11-appendix-a-sharing-the-app-step-by-step)). It needs `Authlib` (in
`requirements.txt`) and a fixed address, so it does not work on random `share_app.py` links.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Sign-up / login codes do not arrive | E-mail is not set up (the sign-in page and the Admin page say so): add `SMTP_USER` and `SMTP_PASSWORD` (Gmail App Password) to `.env` or the secrets, restart, Admin → E-mail → *Check the connection*. Set up but still missing: look in *Spam* / *Promotions*; "refused the login" means the password is not an App Password or 2-Step Verification is off |
| "Could not connect … Is Ollama running?" | Start Ollama (`ollama serve`) or set `OPENAI_API_KEY` |
| "⚠ OpenAI … unavailable (the API key is invalid or revoked)" | Check `OPENAI_API_KEY`; Ollama answers meanwhile |
| "… quota or billing limit is used up" | Add credit at platform.openai.com, or `/provider ollama` |
| Answers are very slow | A local model on a small GPU: set an OpenAI key, use `qwen3:1.7b`, or `--no-welcome` |
| "The model took too long to answer" | Shorter question, a quick command, or a larger `AI_TIMEOUT` |
| Scanned PDF / photo text not read | Install Tesseract (see §1.1) |
| Pictures are not described | `ollama pull qwen2.5vl:3b` (or set `VISION_MODEL`) |
| `/learn` says the safety filter refused | A rare false alarm on code: try again or describe the tool differently |
| A learned tool "was changed after it was approved" | Check the file, then `/learned approve <name>` |
| Web app: "AI not configured" | Put `OPENAI_API_KEY` (or Ollama settings) in `.env` / secrets and restart |
| Web app: file refused | Unsupported type (e.g. `.zip`: unzip first; `.doc`: save as `.docx`) or over the size/count limit |
| Sign-in code never arrives | E-mail is not set up: the code is in `data/outbox/` (Admin page → E-mail); set `SMTP_USER` / `SMTP_PASSWORD` |
| "The mail server refused the login" | Gmail needs an **App Password** (2-Step Verification on), not your normal password |
| "You have used all … tokens of your allowance" | My account → *Request more tokens*; an admin approves it on the Admin page |
| Signed out after refreshing the page | Normal for password/code sign-in (the session lives in the tab); Google sign-in stays signed in |
| No Admin page | Put your e-mail in `ADMIN_EMAILS` and sign in again, or ask another admin |
| "The app's database cannot be opened" | Check `DATABASE_URL` (Postgres address, password, `?sslmode=require`) or that `data/` is writable |
| `share_app.py`: "cloudflared is not installed" | `python share_app.py --download`, or `winget install --id Cloudflare.cloudflared` |
| A model in the picker is greyed out / missing | Users see only allowed models and downloaded local models; an admin can allow models or download them (Admin → Models) |
| "Function tools with reasoning_effort are not supported" | Fixed automatically (reasoning_effort="none" / Responses API); update the app if you still see it |
| A local model is very slow | 1) Admin → Models / `/model`: a ⚠ "running on the CPU" warning → **Restart Ollama** (`/model restart`); 2) use `qwen3:4b-instruct` (no hidden thinking), not `qwen3:4b`; 3) the model may be bigger than the GPU (label "partly on the CPU") |
| `pip install` fails building `regex` (Python 3.15) | Use the pinned `regex==2026.12.19` from `requirements.txt`; install lingua with `pip install --no-deps lingua-language-detector==1.3.4` (optional) |
| A translation contains ⚠ [not translated: …] | That piece failed twice (AI unavailable, allowance used up …); the rest is fine – try again or switch the AI model |
| IndicTrans2 "not ready" | `/engines` says why: install `requirements-indictrans.txt`; accept the model terms on huggingface.co (the models are gated), set `HF_TOKEN`, then `/engines download` |
| "access refused" when downloading IndicTrans2 | Your Hugging Face account has not accepted the terms of that model yet, or `HF_TOKEN` is missing / wrong |
| `/books passages` finds nothing | Download the free texts first: `/books download all` (web: Admin → Literature); protected works have a card only |
| A work's card says *unverified* | The title could not be confirmed in published sources, so no details are shown rather than guessed; corrections are welcome |
| A grammar topic says "not written yet" | That language's own pack does not cover it yet; the general explanation is shown and the Rishi tutor can give examples |
| `/decline` or `/conjugate` refuses a word | Only the patterns and roots the tool knows are generated (Sanskrit: 11 noun patterns, 26 roots + as; Hindi: regular nouns and verbs + common irregulars; Tamil: regular nouns, 8 verbs) |
| The ॐ in the emblem shows as a box | The browser has no Devanagari font (rare): install Noto Sans Devanagari, or use another browser |
| The अनुवाद page says "the AI is not configured" | Put `OPENAI_API_KEY` (or Ollama settings) in `.env` / secrets and restart |
| Translations by the local model are poor | Expected for Indian languages with a 4B model: use OpenAI (`/provider auto`); an offline translator and a trained model are planned |
| A language is detected wrongly or "not certain" | Short texts in languages that share a script (Hindi/Marathi/Nepali …) can be ambiguous; type a longer sentence or choose the language yourself |
| "Ollama is not installed on this computer" | Install it from ollama.com/download; the app starts it and downloads models itself |
| The hero look does not appear | *Settings → Page look* must be *Match my role*, and *Look* (avatar) must be *Automatic*; a hand-picked avatar look wins |
| "The PDF font is missing" | Restore `assets/fonts/DejaVuSans.ttf` and `DejaVuSans-Bold.ttf` (from the project or dejavu-fonts.github.io) |
| Chinese / Japanese text missing from a PDF or picture | Their fonts are not bundled (10-20 MB each): `/languages fonts download` or Admin → Translation engines → *Download the missing fonts* |
| A downloaded PDF has gaps where emoji were | Expected: the PDF font has no emoji; use HTML or Word to keep them |
| The Download button says "Prepare file again" | The chat, format or checkbox changed since the file was prepared; press **Prepare file** |

---

## 9. Limitations and roadmap

**Current limitations**

- **Password and code sign-ins end when the page is refreshed** (Streamlit keeps them in the tab's
  session). Google sign-in survives refreshes.
- **Page looks use CSS on Streamlit's element names,** which a future Streamlit version could change.
- **The Postgres path is written for and unit-tested on SQLite;** run one sign-up on your Postgres
  (e.g. Neon) after deploying to confirm it.
- **Local models are slow on small GPUs,** and a 4B model can't write tools reliably. Use OpenAI
  for `/learn`.
- **Old `.doc`/`.ppt` files, archives and password-protected Office files** aren't read.
  Encrypted AES PDFs need `pip install cryptography`.
- **Search is keyword-based (BM25):** very different wording for the same idea can miss.
- **Learned tools are pure computations only,** with no internet or files, by design.

**Roadmap ideas**

- "Remember me" for password sign-in (a signed, expiring session token).
- Optional semantic search (embeddings) alongside BM25.
- Monthly automatic allowance resets per account.
- Semantic file search with a local embedding model (`nomic-embed-text` is already in the catalogue).
- Streaming answers word by word in the web app.
- More learned-tool safety tooling (expiry, per-tool usage limits).

---

## 10. How the project grew

| Step | File (kept locally in `Archive/old_assistants_2026-12-20.zip`) | What it added |
|---|---|---|
| 1 | `hello_ai.py` | One question to a local model, one answer |
| 2 | `assistant.py` | A chat loop with clear errors (no memory) |
| 3 | `assistant_2.py` | Memory: the conversation is sent with each message |
| 4 | `assistant_3.py` | Roles and an AI-written welcome |
| 5 | `assistant_4.py` | Tools: calculator, maths library, clock, passwords, dice |
| 6 | **`assistant_5.py`** | Stand-alone; files and images, search, privacy, PINs/QR, provider chain, learning |
| 7 | **`app.py`** | The web app with per-visitor isolation and the avatar |
| 8 | **accounts & sharing** | Database with token accounting, e-mail accounts (password, OTP, Google), allowances and renewals, parallel processing, readable maths, role-based page looks, multipage app, public link, Colab and Databricks |
| 9 | **model choice** | 40-model catalogue with official prices, every OpenAI model callable (reasoning setting, Responses API, self-repair), web picker and `/model`, automatic Ollama downloads, admin model settings, benchmark |
| 10 | **heroes & downloads** | 20 DC and Marvel superhero roles with their own page looks (colours, patterns, fonts, emblems, logo, tab icon, motto), 5 extra everyday roles, grouped role picker, chat downloads in 11 formats from the web, History and the terminal |
| 11 | **languages** | Phase 1: 22 Indian + 29 world and neighbouring languages, automatic detection, script conversion (incl. Ol Chiki, Meetei Mayek, Urdu), native digits and numbers in words, bundled Noto fonts. Phase 2: the translation engine (parallel pieces and targets, private text protected, right-script checks, quality check), `/translate`, `/detect`, `/translit`, `/numwords`, `--translate`, four chat tools. Phase 3: the Vedic dawn/dusk looks, the Rishi avatar and role, the 🪔 Anuvāda page (translate, script converter). Phase 4: the grammar course (5 levels × 60 topics), Hindi and Sanskrit packs, packs for the other 13 Indo-Aryan languages, Tamil, Telugu, Kannada and Malayalam packs, Bodo, Manipuri and Santali packs (all 22 languages covered), exact Sanskrit, Hindi and Tamil tools, alphabets of all 22 languages, practice, the Rishi tutor. Phase 5: the literature catalogue (about 210 cards, nothing invented, copyright by code), free public-domain texts with citations, `/books` `/book` `/ask-book`, two chat tools, the 📚 Literature tab, Admin → Literature, LITERATURE.md. Phase 6: engines auto / ai / indictrans (optional offline IndicTrans2 with script unification and batching), the translation benchmark (chrF by back-translation, script and language checks, badges, LANGUAGES.md), Admin → Translation engines. Phase 7: `rishi-indic` (Modelfile), retrieval of grammar / literature for the local model, the fine-tuning dataset and Colab notebook, GGUF import, keep-only-if-better, `/train`. Phase 8: every script in PDF and picture downloads (HarfBuzz, resvg), `/languages fonts`, database schema 3 (translations, literature questions, preferred languages), Admin → Languages |
| 12 | **study roadmap** *(in progress)* | Phase 1: math, physics, chemistry and computer science × 6 stages (primary school to PhD) from the study roadmap plus 🌐 free resources from the open internet, live link checks, prerequisites, the AI-agent shortcut, research advice, ROADMAP.md, `/roadmap`, the `study_roadmap` chat tool, a `subject` field in the shared calculator registry. Phase 2: the maths update - 41 new operations (537 in all) following the roadmap's topic groups from primary school to PhD, coverage by stage. Phase 3: 196 physics calculators for stages 1-4 (primary school to the university core) with CODATA 2022 constants, unit conversion and dimensional analysis. Phase 4: master's and PhD physics (72 more, 268 in all), including a quantum-circuit simulator, ΛCDM distances and an Ising Monte Carlo on several processes. Phase 5: 86 chemistry calculators for stages 1-4 - the periodic table, a formula and SMILES reader, an equation balancer (also redox in acid or base), thermochemistry, equilibrium, pH, electrochemistry, VSEPR, MO and crystal-field theory, biochemistry and analytical chemistry. Phase 6: master's and PhD chemistry (40 more, 126 in all) - term symbols, Wade's rules, Eyring and Marcus theory, STO-3G Hartree-Fock for H₂ and HeH⁺, Lennard-Jones molecular dynamics, pharmacokinetics, battery capacity and 13 PhD research demos - plus the chemistry safety guardrail, which refuses requests to make or use weapons or drugs, or to hurt someone, before any AI model is called. Phase 7: 90 computer-science calculators for stages 1-4 - from a floor robot and a safe spreadsheet-formula reader to IEEE 754, Karnaugh maps, a Thompson-NFA regex engine, SQL in a read-only sandbox, AVL trees, max flow, CPU scheduling, paging, caches, pipeline hazards, TCP congestion control, normal forms, A* and alpha-beta - every one tracing its working, and none running user input as code. Phase 8: master's and PhD computer science (49 more, 139 in all) - Hindley-Milner type inference, the lambda calculus, BPE and transformer sizing, Q-learning, MESI, quorums and consistent hashing, differential privacy and secret sharing, PageRank, ray tracing, sequence alignment, and 19 PhD demos from Chinchilla scaling laws and pass@k to prompt-injection screening, zero-knowledge proofs and homomorphic encryption; every group of all six computer-science stages now has calculators. Next: the 🎓 Study page |
| 13 | **tool pages & अनुवाद** | Phase A: the 🧮 Calculator page (all four subjects, automatic forms, no AI), 🔐 Strong password, 🎲 Roll dice and 🕰️ World clock pages, the left panel on every page, `toolbox/calculator_forms.py`, `test_tool_pages`. Phase B: the 🪔 अनुवाद page (its name in Devanagari only) keeps only Translate and Script converter (grammar, alphabets, practice and literature stay in the chat), Urdu is not offered there (typed or detected Urdu is refused without an AI call), the Numbers section is gone, LITERATURE.md removed (the catalogue document is made on demand), LANGUAGES.md lists the page's 21 languages. Phase C: the rules-first translator `toolbox/anuvada/` (clean-up, phrase book with near matches, approved translations, Sanskrit sandhi-viccheda with vidyut + Monier-Williams, grammar and meanings, repair of unreadable groups, dictionaries, the AI given the rules' reference at temperature 0, answers kept for repeatable results), database schema 4, `python -m toolbox.anuvada setup`, rules without any AI, `test_anuvada_rules`. Phase D: the Translate tab shows 📏 *What the rules found* with the word-meaning table after sandhi-viccheda and says who translated each card, *Mark as correct* (approved translations), file upload (Word, PDF, text, Markdown, OpenDocument, RTF, HTML) with downloads as text, Word or PDF, Admin → Translation engines: rules status, set-up, saved answers, approved translations. Phase E: the Script converter writes a text in every script at once (43: the 21 Indian languages, 7 old Indian scripts, 17 scripts of other countries, 5 romanisations) in parallel, `toolbox/anuvada/all_scripts.py`, the same scripts in the single-script list, *Try a śloka*, a text download. Phase F: the Vedic mantra watermark (Gāyatrī mantra at dawn, Śānti mantra at dusk, contrast-checked, ॐ Mantra watermark switch, named with its meaning at the bottom), a toran garland and lotus shade in the header, saffron tabs, cards that lift, a focus ring |
| 14 | **विद्यावर्धिनी सखा: questions, LaTeX, history, themes** | Phase H: the app is renamed **विद्यावर्धिनी सखा** (one constant, `toolbox.APP_NAME`; the AI is told its name), the Chat page loses the password / dice / clock buttons (typed requests still work), the 📁 files panel and the avatar picture upload only on the Chat page (no upload on the tool pages), uploads on अनुवाद (and soon Calculator) take any document-reader type with OCR for pictures (`toolbox/page_files.py`), every web download is a PDF (chat, saved conversations, translations, every-script cards, QR codes). Phase I: database schema 5 `page_results` – every answer on every page with who answered it, latency, AI time and input / output / total tokens (`webui/history.py`, `ai_provider.capture_usage`, the chat Recorder), My account → Answers, Admin → *Answers on every page*, `test_page_results`. Phase J: answers drawn with LaTeX – `toolbox/math_latex.py` (own safe parser: expressions, chemistry, matrices, numbers, steps; every formula of the 1,070 calculator examples checked with KaTeX) and `webui/rich_output.py` (highlighted final answer, formulas, numbered steps, tables) on the Calculator page; अनुवाद shows the sandhi equations and escapes notes, warnings and back-translations (stray `$` or `*` no longer garble them), `test_rich_output`. Phase K: the Calculator answers questions – `toolbox/question_solver.py` (splitting, automatic and mixed subjects, toolbox patterns for equations, calculus, statistics, percentages, interest, units, matrices, chemistry, number bases and formulas from the values in the question; Ollama for 45 s, then OpenAI; all questions in parallel, answers in order), the *❓ Ask questions* tab with uploads of any type and a PDF of the answers, `ProviderChain.complete(provider_order, provider_timeouts)`, `test_question_solver`. Phase L: अनुवाद *❓ Ask, one by one* – `toolbox/anuvada/questions.py` (request parser; rules → IndicTrans2 → Ollama 45 s → OpenAI through `OrderedClient`; meanings and sandhi from the Sanskrit analysis without AI; the rules settle the source language of known phrases so no AI call is needed to detect it; all requests in parallel, answers in order with steps), uploads of any type, PDF, `test_anuvada_questions`. Phase M: themed pages – `toolbox/page_themes.py` (original drawings, all contrast-checked, animations stop for reduced motion): the Calculator's subject formula watermark (mixed for mixed sets), Strong password in a cryptographic Matrix-style look with falling code and a padlock, Roll dice in an inception / probability look with dream levels and a spinning top, World clock in an interstellar / time look with a starfield, a black hole and orbit rings; `session.apply_tool_theme`, `test_page_themes`. Phase N: speed – the toolbox-answer cache (a question asked again is answered at once) and a background warm-up of the 1,070 calculators when the app starts (`toolbox/warmup.py`, `WARMUP`); SHARING.md, MODELS.md and LANGUAGES.md folded into this README as Appendices A–C (the language report is now written into Appendix C), README, final tests, secrets scan, push |
| 15 | **e-mail, models, databases, phones, film-inspired themes** | Phase O: sign-up and login codes really e-mailed – SMTP set up with a Gmail App Password (spaces removed automatically), one retry after a dropped connection, `mailer.check_connection()` and Admin → E-mail → *Check the connection* (sends nothing), the sign-in page says "sent" only when it was and reminds people of the Spam folder, a clear warning (sign-in and Admin) while e-mail is not set up, `MAIL_OUTBOX_ONLY` so the tests never send real e-mail. Phase P: Claude, Gemini, Groq and OpenRouter as placeholders that switch on with a key (`ai_provider.CLOUD_SETTINGS`, OpenAI-compatible addresses, key checks without tokens, shown only when valid), `model_catalog.CLOUD_MODELS` (prices, free tiers, defaults), qwen4 in the Ollama catalogue, the picker, Admin → Models → *Cloud providers*, `/model` names, parallel provider checks at start-up, `test_cloud_providers`. Phase Q: input from databases – `toolbox/db_source.py` and `webui/db_input.py` (PostgreSQL, MySQL / MariaDB, SQL Server, Oracle, Snowflake, uploaded SQLite; read-only SELECT built by the app, time limits, 1,000 rows, passwords only in the session and hidden in messages, private addresses for admins only) on the Calculator, अनुवाद and the Chat; drivers in `requirements.txt`; `test_db_source`. Phase R: a phone layout for every page (`webui/responsive.py`: stacked headers, one column, full-width main buttons, 44 px tap targets, 16 px text boxes, scrolling tables, lighter backgrounds without animation), checked in phone-sized screenshots of the real app (390 × 844) and in `test_tool_pages`. Phase S: four Calculator subject looks (`page_themes`: mind / cosmos / lab / mirror – chalkboard, cosmos, desert lab, cracked glass; original designs borrowing a mood only, contrast-checked, element tiles and cracked-glass drawings), *Choose a calculator* replaced by a collapsed *Browse all 1,070 calculators* section, one-weight Google fonts requested correctly; `test_page_themes`, `test_question_solver` |

Every earlier feature lives on in `assistant_5.py`: `--ask` (hello_ai), `memory off` (assistant),
memory (assistant_2), roles (assistant_3) and all tools and commands (assistant_4).

---

## 11. Appendix A: Sharing the app (step by step)

There are five ways to let other people use the web app. Pick one:

| Way | Link | Runs on | Good for |
|---|---|---|---|
| [1. Quick public link](#1-quick-public-link-share_apppy) | random, changes each time | your computer | showing it to someone today |
| [2. Streamlit Community Cloud + Neon](#2-permanent-streamlit-community-cloud--neon-postgres) | fixed, e.g. `assistant5.streamlit.app` | Streamlit's servers (free) | a permanent app for many people |
| [3. Google Colab](#3-google-colab) | random | a free Google machine | running it without installing anything |
| [4. Databricks notebook](#4-databricks-notebook) | workspace link (+ optional public link) | your Databricks cluster | teams that use Databricks |
| [5. Databricks Apps](#5-databricks-apps) | fixed workspace app link | Databricks | a managed app inside Databricks |

In every case visitors **sign in with their own account**, and every account has a **token allowance**
(default 100,000 tokens). When it runs out they ask for more under *My account*, and an admin approves it.
That protects your OpenAI credit.

---

### Before you share (checklist)

1. **`ADMIN_EMAILS`** – your e-mail, so your account becomes an admin when you sign in.
2. **`AUTH_SECRET`** – long random text (`python -c "import secrets; print(secrets.token_urlsafe(48))"`).
3. **E-mail** (see [Setting up e-mail](#setting-up-e-mail-gmail)) – otherwise sign-in codes are only saved in
   `data/outbox` on the server and your visitors cannot receive them.
4. **`DEFAULT_TOKEN_QUOTA`** – tokens for each new account (default 100000).
5. On <https://platform.openai.com> set a **monthly budget** for the key as a second safety net.
6. Never share `.env` or `.streamlit/secrets.toml` – they hold your keys. (`git` ignores them, and
   `python share_app.py --zip` leaves them out.)

---

### 1. Quick public link (`share_app.py`)

Your computer runs the app; Cloudflare gives it a public `https://….trycloudflare.com` address.

```powershell
.venv\Scripts\python share_app.py --download     # first time: also downloads cloudflared
.venv\Scripts\python share_app.py                # later
```

It prints the link – send it to people. It works while the window stays open; **Ctrl+C** stops it.
The link changes every time. Google sign-in does not work on these random links (password and e-mail-code
sign-in do). If the app is already running: `python share_app.py --no-app`.

You can also install cloudflared yourself: `winget install --id Cloudflare.cloudflared` (Windows),
`brew install cloudflared` (macOS).

---

### 2. Permanent: Streamlit Community Cloud + Neon Postgres

Streamlit Community Cloud runs the app for free, but its disk is wiped on every restart. A free **Neon**
Postgres database keeps accounts, conversations and token usage safe.

**a) Create the database (Neon)**
1. Sign up at <https://neon.tech> → *New project* (pick a region near your users).
2. *Connection details* → copy the connection string, e.g.
   `postgresql://user:password@ep-xyz.eu-central-1.aws.neon.tech/neondb?sslmode=require`.
   The app creates its tables on first start.

**b) Put the project on GitHub**
```powershell
git init
git add .
git commit -m "Assistant 5"
git remote add origin https://github.com/<you>/assistant5.git
git push -u origin main
```
`.gitignore` keeps `.env`, `.streamlit/secrets.toml`, `data/`, `.venv/` and `Archive/` out of the repository.

**c) Deploy**
1. <https://share.streamlit.io> → *Create app* → your repository, branch `main`, main file `app.py`.
2. *Advanced settings* → Python **3.12** → paste your secrets (TOML), for example:
   ```toml
   OPENAI_API_KEY = "sk-..."
   DATABASE_URL = "postgresql://user:password@ep-xyz.neon.tech/neondb?sslmode=require"
   AUTH_SECRET = "a-long-random-value"
   ADMIN_EMAILS = "you@example.com"
   SMTP_USER = "yourname@gmail.com"
   SMTP_PASSWORD = "abcd efgh ijkl mnop"
   APP_URL = "https://assistant5.streamlit.app"
   ```
   (all names are explained in `.streamlit/secrets.toml.example`)
3. *Deploy*. `packages.txt` installs Tesseract, so text in pictures can be read.

**Optional – Sign in with Google:** create an OAuth client (type *Web application*) at
<https://console.cloud.google.com/apis/credentials>, add `https://<your-app>.streamlit.app/oauth2callback` as an
authorised redirect URI, and add to the secrets:
```toml
[auth]
redirect_uri = "https://<your-app>.streamlit.app/oauth2callback"
cookie_secret = "another-long-random-value"
client_id = "xxxx.apps.googleusercontent.com"
client_secret = "xxxx"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

---

### 3. Google Colab

1. On your computer: `python share_app.py --zip` → makes `assistant5_project.zip` (no keys, no personal files,
   no database) next to the project folder. Or push the project to GitHub.
2. Open <https://colab.research.google.com> → *Upload* → `notebooks/run_on_colab.ipynb`.
3. Add your keys as Colab **Secrets** (🔑 icon): `OPENAI_API_KEY`, and ideally `ADMIN_EMAILS`, `DATABASE_URL`,
   `SMTP_USER`, `SMTP_PASSWORD`. Switch on *Notebook access*.
4. Run the cells in order. Step 4 prints the public link.

Colab stops idle runtimes; then the link stops too. Without `DATABASE_URL` the data is lost when that happens.

---

### 4. Databricks notebook

1. Put the project in the workspace (*Workspace → Create → Git folder*, or import and unzip the zip).
2. Store keys in a secret scope named `assistant5` (key names as in the notebook).
3. Open `notebooks/run_on_databricks.py` on a **classic all-purpose cluster** (not serverless) and run it.
   Step 4 shows a workspace link (driver proxy – workspace users only); step 5 adds an optional public link.

---

### 5. Databricks Apps

`app.yaml` in the project folder is ready for Databricks Apps:
1. *Compute → Apps → Create app → Custom*, source = the project folder.
2. Add app resources of type **Secret** with the keys `openai-api-key`, `database-url`, `auth-secret`
   (or delete the matching lines in `app.yaml`), and set `ADMIN_EMAILS` in `app.yaml`.
3. Deploy. Databricks installs `requirements.txt` and starts Streamlit on the right port.
Tesseract is not available there, so text in pictures is not read. Use `DATABASE_URL` (Neon or Databricks
Lakebase Postgres), because the app's disk is temporary.

---

### Setting up e-mail (Gmail)

Sign-up codes, one-time sign-in codes, password resets and token notifications are e-mailed.
1. Google Account → *Security* → turn on **2-Step Verification**.
2. Google Account → *Security* → **App passwords** → create one (e.g. "Assistant 5") → copy the 16 letters.
3. Set `SMTP_USER` = your Gmail address and `SMTP_PASSWORD` = those 16 letters (in `.env`, the secrets, or Colab
   / Databricks secrets). Your normal Gmail password does **not** work here. Google shows the App Password in
   four groups (`abcd efgh ijkl mnop`) – the spaces may be kept, the app removes them.
4. Restart the app, then Admin page → *E-mail* → **Check the connection** (logs in, sends nothing) and *Send me a
   test e-mail*.

A dedicated sending account (for example `yourapp@gmail.com`) is better than your personal address. Gmail sends
about 500 e-mails a day; for more, use a mail service such as Brevo or Resend with the same `SMTP_*` settings. The
sign-in page says "sent" only when the e-mail really went out and reminds people to look in *Spam*; a dropped
connection is tried once more. While e-mail is **not** set up, the sign-in page says plainly that no e-mail was
sent and the Admin page shows a warning.

Until e-mail is set up, codes are saved in `data/outbox` (visible on the Admin page). For testing on your own
computer only, `SHOW_CODES_WITHOUT_EMAIL=true` shows codes on screen.

---

### Letting someone run it on their own computer

Send them the zip from `python share_app.py --zip`. They:
```powershell
cd assistant5
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
# create a file named .env with at least:  OPENAI_API_KEY=sk-...  and  ADMIN_EMAILS=their@email.com
.venv\Scripts\streamlit run app.py          # the web app
.venv\Scripts\python assistant_5.py         # or the terminal assistant
```
They use their own OpenAI key and their own local database.

---

## 12. Appendix B: Choosing an AI model

> **Update 2026-12-23:** Claude, Gemini, Groq and OpenRouter can now be switched on with an API key – see
> [§2.6](#26-choosing-the-ai-model) (*More cloud providers*). They were not part of the benchmark below.

Assistant 5 can use 20 OpenAI models (in the cloud) and 20 Ollama models (on your own computer).
This page says which ones to use and why. The recommendations come from a benchmark run on 21 Dec 2026.

### The short answer

| Use | Recommended model | Why |
|---|---|---|
| **Everyday use (cloud)** | **`gpt-6-luna`** | Answered all 8 test tasks correctly at the lowest cost: about **$0.0002 per question** |
| Cloud, no special handling | `gpt-4o-mini` | Also 8/8, about 40% more expensive |
| **On your computer (4 GB GPU)** | **`qwen3:4b-instruct`** | Free and private; about **10 s per question**, 7/8 (the 8th answer was right but written in words) |
| On your computer, most accurate | `qwen3.5:4b` | 8/8; about 18 s per question; also reads pictures |
| **Describing pictures** | **`qwen3.5:4b`** | Read the total from a test invoice correctly in 47 s |
| Text in scanned pictures | `glm-ocr` | Also correct, but slower here (119 s) |
| **Avoid on small GPUs** | `qwen3:4b` (thinking edition) | Correct, but about **98 s per question**: it writes ~1,100 hidden "thinking" words before each answer |

Choose a model in the web app's sidebar (**🧠 AI model**), on the Admin page (**Models**: defaults for
everyone), or in the terminal with `/model` (see section 2.6).

### How the models were tested

Every model answered the same 8 tasks **through the real assistant**: the same tool selection, file
search and tool loop as in normal use. A task passed only if the answer contained the right result
*and* the right tool was used (or none, where none is needed).

| # | Task | Passed if |
|---|---|---|
| 1 | What is 17% of 2,340? | calculator used, answer 397.8 |
| 2 | What time is it in Tokyo right now? | time tool used, a time given |
| 3 | What is the net pay in my payslip? (a fictional sample payslip) | answer 50,000, taken from the file |
| 4 | 5,000 at 8% a year for 3 years, compounded quarterly | 6,341.21 |
| 5 | Make me a 16-character alphanumeric password | password tool used, a 16-character password given |
| 6 | Solve x² − 5x + 6 = 0 | both roots, 2 and 3 |
| 7 | Explain photosynthesis in two short sentences | a correct explanation (no tool needed) |
| 8 | Return JSON with the city and country for Paris | valid JSON with "France" (used when the assistant learns new tools) |

Prices are OpenAI's official Standard prices (checked 21 Dec 2026). Local models cost nothing to run.

### Cloud models (OpenAI)

| Model | Score | Total tokens (in / out) | Cost for 8 questions | Avg. time |
|---|---|---|---|---|
| **gpt-6-luna** | **8/8** | 12,869 / 349 | **$0.0015** | 3.2 s |
| gpt-4o-mini | 8/8 | 12,088 / 450 | $0.0021 | 2.5 s |
| gpt-5.4-nano | 8/8 | 14,956 / 537 | $0.0037 | 2.1 s |
| gpt-5.4-mini | 8/8 | 12,200 / 377 | $0.0109 | 2.1 s |
| gpt-6.1-terra | 8/8 | 12,815 / 315 | $0.0144 | 2.7 s |

Every candidate got everything right, so **cost decides**. `gpt-6-luna` costs about a tenth as much as
`gpt-6.1-terra` for the same results. The expensive models (gpt-5.1 and up, Sol, Astra, Codex, Pro) were
not benchmarked. At 10–200 times Luna's price they bring no benefit for these everyday tasks, so only
admins can choose them unless an admin allows them for everyone.

**All 20 models work with the assistant's tools.** OpenAI's newer models need special handling, which
the app does automatically (README §3.20):
- Luna, Terra and gpt-5.6-sol need `reasoning_effort="none"` with tools.
- gpt-6.2-sol, both Astra models, Codex and Pro only accept tools through OpenAI's newer Responses API.

### Local models (Ollama) on a GTX 1650 with 4 GB

| Model | Score | Output words generated | Avg. time per question |
|---|---|---|---|
| **qwen3:4b-instruct** | 7/8 ¹ | 530 | **9.5 s** |
| qwen3.5:4b (thinking off) | **8/8** | 709 | 17.6 s |
| qwen3:4b (thinking edition) | 8/8 | 8,841 | 98.2 s |

¹ The payslip answer was correct ("Rupees Fifty Thousand Only") but in words; the test expects the digits.

**What made local models slow, and what fixed it**

| Situation | One simple question |
|---|---|
| Model running on the **CPU** after Ollama updated itself while an old server kept running | 176–280 s (one question timed out) |
| Thinking edition on the GPU | 23–27 s |
| `qwen3.5:4b` with thinking on | 151 s |
| `qwen3.5:4b` with thinking **off** | 2.4 s |
| **`qwen3:4b-instruct`** | **1.1 s** |

A full question in the app takes longer (about 6–20 s with `qwen3:4b-instruct`), because the assistant
sends its instructions and tools and usually runs a tool before answering.

The app now does the following automatically:
- **turns thinking off** where a model allows it;
- **warns** when a model runs on the CPU although there is a GPU, with **Restart Ollama** / `/model restart`;
- **keeps the chosen model loaded** for 30 minutes.

For the best speed, Ollama is set to use flash attention, an 8-bit conversation cache and an 8,192-token
context. These are Windows user environment variables; see the README configuration table.

**Too big for a 4 GB GPU** (they run mostly on the CPU and are very slow): `gemma4`, `mistral`, `llama3.1`,
`qwen2.5:7b`, `deepseek-r1:7b`. **Need more memory than 16 GB:** `gpt-oss:20b`, `qwen3-coder:30b`.
**Cannot use the assistant's tools:** `gemma3`, `gemma2`, `llama3`, `phi3`, `llava`.
**Not chat models** (they turn text into numbers for search): `nomic-embed-text`, `mxbai-embed-large`, `bge-m3`.
On a bigger GPU the same lists apply, except that larger models then fit. The pickers show this for your
own computer.

### Pictures

| Model | Read "INVOICE TOTAL 1890" from a picture | Time |
|---|---|---|
| **qwen3.5:4b** | ✓ "1890" | 47 s |
| glm-ocr | ✓ "LAKEVIEW BAKERY / INVOICE TOTAL 1890" | 119 s |

### Run the benchmark yourself

```powershell
.venv\Scripts\python tests\live\live_model_benchmark.py openai              # about 3 US cents
.venv\Scripts\python tests\live\live_model_benchmark.py ollama              # installed local models
.venv\Scripts\python tests\live\live_model_benchmark.py pictures            # local picture models
.venv\Scripts\python tests\live\live_model_benchmark.py openai gpt-6-luna   # one model
```

Results are saved to `Output_Files/model_benchmark.json`. That file is kept out of git because it
records your computer's details.

---

## 13. Appendix C: Languages – quality and coverage

<!-- languages-report:start -->
<!-- Generated by toolbox.languages.report.languages_markdown() from the language registry, the grammar packs, the literature catalogue and toolbox/languages/benchmark.json. -->

What the assistant can do in each of the 21 Indian languages of the अनुवाद page, and how well each translation engine translates into it (Urdu is not offered on that page and is left out here; the chat still translates it). See also [README §2.8](#28-translating) and [Appendix B](#12-appendix-b-choosing-an-ai-model).

### Translation quality

Measured on 2026-12-22: 6 English sentences translated into each language, translated back into English by the judge (OpenAI gpt-6-luna) and scored with **chrF** (0-100) against the original. Badges: 🟢 good ≥ 55, 🟡 fair ≥ 40, 🔴 weak. *Script* is the share of letters written in the language's own script; *⚠ other language* means the language detector found the answer was written in another language (for example Hindi instead of Bodo) - such answers are always weak, whatever their score.

Engines: **OpenAI** = `gpt-6-luna`; **Local (Ollama)** = `qwen3:4b-instruct`.

| Language | OpenAI | Local (Ollama) |
|---|---|---|
| অসমীয়া · Assamese | 🟢 86.3 · script 100% | 🔴 36.2 · script 100% |
| বাংলা · Bengali | 🟢 90.1 · script 100% | 🟢 69.5 · script 100% |
| बड़ो · Bodo | 🟢 56.0 · script 100% | 🔴 55.9 · script 100% · ⚠ other language |
| डोगरी · Dogri | 🟢 84.4 · script 100% | 🔴 60.2 · script 100% · ⚠ other language |
| ગુજરાતી · Gujarati | 🟢 91.8 · script 100% | 🟡 49.0 · script 100% |
| हिन्दी · Hindi | 🟢 83.3 · script 100% | 🟢 68.5 · script 100% |
| ಕನ್ನಡ · Kannada | 🟢 85.6 · script 100% | 🟡 47.3 · script 100% |
| کٲشُر · Kashmiri | 🟢 75.7 · script 100% | ⚠ ToolboxError: Request timed out. |
| कोंकणी · Konkani | 🟢 78.5 · script 100% | 🔴 50.5 · script 100% · ⚠ other language |
| मैथिली · Maithili | 🟢 86.3 · script 100% | 🔴 62.6 · script 100% · ⚠ other language |
| മലയാളം · Malayalam | 🟢 88.0 · script 100% | 🔴 39.9 · script 100% |
| ꯃꯤꯇꯩꯂꯣꯟ · Manipuri (Meitei) | 🟡 48.0 · script 100% | ⚠ ToolboxError: Request timed out. |
| मराठी · Marathi | 🟢 91.0 · script 100% | 🟢 55.6 · script 100% |
| नेपाली · Nepali | 🟢 89.3 · script 100% | 🟡 51.0 · script 100% |
| ଓଡ଼ିଆ · Odia | 🟢 85.4 · script 100% | 🔴 31.0 · script 100% |
| ਪੰਜਾਬੀ · Punjabi | 🟢 87.0 · script 100% | 🟢 63.4 · script 100% |
| संस्कृतम् · Sanskrit | 🟢 88.5 · script 100% | 🔴 81.6 · script 100% · ⚠ other language |
| ᱥᱟᱱᱛᱟᱲᱤ · Santali | 🟢 58.1 · script 100% | ⚠ ToolboxError: Request timed out. |
| سنڌي · Sindhi | 🟢 86.4 · script 100% | ⚠ ToolboxError: Request timed out. |
| தமிழ் · Tamil | 🟢 89.0 · script 100% | 🟡 48.1 · script 100% |
| తెలుగు · Telugu | 🟢 85.8 · script 100% | ⚠ ToolboxError: Request timed out. |
| **Average** | 81.6 | 54.4 |

Back-translation scores show how much meaning survives the round trip; they do not replace a native speaker's review. Short sentences and a single judge make small differences (± 3 points) meaningless.

#### IndicTrans2 (offline)

AI4Bharat's IndicTrans2 (MIT licence) is optional: `pip install -r requirements-indictrans.txt`, accept the model terms on huggingface.co (the models are gated), set `HF_TOKEN`, then `/engines download` (or Admin → Translation engines). In *Auto* mode it replaces the small local model when OpenAI is not available.

*Not in the table above: its models were not downloaded when the benchmark ran.*

### Coverage by language

| Language | Scripts | Family | Grammar topics | Examples | Review | Literature (verified) | Numbers in words |
|---|---|---|---|---|---|---|---|
| অসমীয়া · Assamese | assamese | Indo-Aryan | 14 / 60 | 16 | standard | 10 (10) | – |
| বাংলা · Bengali | bengali | Indo-Aryan | 43 / 60 | 62 | standard | 10 (10) | – |
| बड़ो · Bodo | devanagari, latin | Tibeto-Burman | 9 / 60 | 6 | needs review | 10 (2) | – |
| डोगरी · Dogri | devanagari | Indo-Aryan | 5 / 60 | 1 | needs review | 10 (6) | – |
| ગુજરાતી · Gujarati | gujarati | Indo-Aryan | 23 / 60 | 26 | standard | 9 (9) | – |
| हिन्दी · Hindi | devanagari | Indo-Aryan | 60 / 60 | 134 | standard | 10 (10) | ✓ |
| ಕನ್ನಡ · Kannada | kannada | Dravidian | 17 / 60 | 16 | standard | 10 (10) | – |
| کٲشُر · Kashmiri | perso_arabic, devanagari | Indo-Aryan (Dardic) | 5 / 60 | 1 | needs review | 10 (5) | – |
| कोंकणी · Konkani | devanagari, latin, kannada | Indo-Aryan | 8 / 60 | 4 | needs review | 10 (3) | – |
| मैथिली · Maithili | devanagari, tirhuta | Indo-Aryan | 7 / 60 | 3 | needs review | 10 (7) | – |
| മലയാളം · Malayalam | malayalam | Dravidian | 16 / 60 | 18 | standard | 10 (10) | – |
| ꯃꯤꯇꯩꯂꯣꯟ · Manipuri (Meitei) | meetei_mayek, bengali | Tibeto-Burman | 11 / 60 | 9 | needs review | 10 (6) | – |
| मराठी · Marathi | devanagari | Indo-Aryan | 32 / 60 | 38 | standard | 10 (10) | – |
| नेपाली · Nepali | devanagari | Indo-Aryan | 15 / 60 | 14 | standard | 10 (10) | – |
| ଓଡ଼ିଆ · Odia | odia | Indo-Aryan | 15 / 60 | 12 | standard | 10 (10) | – |
| ਪੰਜਾਬੀ · Punjabi | gurmukhi, perso_arabic | Indo-Aryan | 23 / 60 | 24 | standard | 10 (10) | – |
| संस्कृतम् · Sanskrit | devanagari, latin | Indo-Aryan (classical) | 60 / 60 | 90 | standard | 10 (10) | – |
| ᱥᱟᱱᱛᱟᱲᱤ · Santali | ol_chiki, devanagari, latin | Austroasiatic | 10 / 60 | 9 | needs review | 9 (4) | – |
| سنڌي · Sindhi | perso_arabic, devanagari | Indo-Aryan | 6 / 60 | 3 | needs review | 10 (8) | – |
| தமிழ் · Tamil | tamil | Dravidian | 25 / 60 | 37 | standard | 9 (9) | ✓ |
| తెలుగు · Telugu | telugu | Dravidian | 18 / 60 | 21 | standard | 10 (10) | ✓ |

*Needs review* marks languages with few published references: their grammar packs are kept small and every page says that a native speaker should check them.
<!-- languages-report:end -->
