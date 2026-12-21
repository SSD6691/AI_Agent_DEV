# Assistant 5: an AI agent with tools, files, roles and a face

Assistant 5 is a production-style AI agent written in Python. You can use it in a **terminal**
(`assistant_5.py`) or as a **web app** (`app.py`, built with Streamlit) that other people can use.

It answers questions with **real tools first**: a calculator, a maths library of 496 operations,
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
| 🎛️ **Model choice** | Pick any of 20 OpenAI and 20 Ollama models (web sidebar or `/model`); official prices, GPU fit, recommendations; local models are **downloaded automatically** ([MODELS.md](MODELS.md)) |
| 🧮 **Tools** | 24 AI tools in 6 groups + 25 quick commands; the AI is told to *always* use a tool for facts |
| 📁 **Files** | 14 kinds of document + 96 image formats, BM25 search with citations ("payslip.pdf, page 1") |
| 🖼️ **Images** | Facts/EXIF/GPS, text via OCR (Tesseract), descriptions via a local vision model |
| 🎓 **Learning** | When no tool fits, the AI can write a new one: safety-checked, sandbox-tested, saved only after you approve |
| 🎭 **Roles & avatar** | 25 drawn avatar themes × 7 expressions, made locally as SVG; 30 ready-made roles incl. 20 superheroes |
| 🦸 **Superhero looks** | Each hero gets its own page: colours, original background pattern, Google fonts, emblem, logo, tab icon, motto, corner style, avatar colours (tone only – tools and facts unchanged) |
| ⬇️ **Chat download** | 11 formats (DOCX, PDF, XLSX, PPTX, HTML, MD, TXT, CSV, JSON, PNG, JPEG) in the role's colours; generated passwords and PINs left out by default |
| 👤 **Accounts** | Sign up with e-mail (confirmed by code), password or one-time code (OTP) sign-in, forgot password, Google sign-in, admins |
| 🗄️ **Database** | SQLite locally or Postgres (`DATABASE_URL`): users, conversations, messages, tool calls, files, token usage, audit log |
| 🎟️ **Token allowance** | Per-account allowance (default 100,000), checked before every AI call; renewal requests approved by admins, e-mail notifications |
| ⚡ **Parallel** | Many visitors answered at once, parallel tool calls, files parsed in parallel processes, parallel OCR and dashboards |
| ➗ **Readable maths** | LaTeX drawn properly on the web (`$$ M = \frac{275625}{525} $$`), plain Unicode in the terminal (`M = 275625/525 = 525`) |
| 🎨 **Role looks** | 25 page looks (colours, background, fonts) that follow the role, text-size control, all checked for WCAG contrast |
| 🔗 **Sharing** | Public link (`share_app.py`), Streamlit Cloud + Neon, Google Colab, Databricks notebook and Databricks Apps ([SHARING.md](SHARING.md)) |
| 🔒 **Privacy & safety** | ID numbers masked before cloud AI, file text treated as data, two-layer code sandbox, hashed passwords and codes, generated secrets never stored |
| ✅ **Tested** | 27 automated test suites (no network needed) on Python 3.15, plus live tests and a model benchmark |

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
4. [Configuration](#4-configuration)
5. [Security and privacy model](#5-security-and-privacy-model)
6. [Testing](#6-testing)
7. [Deployment guide](#7-deployment-guide)
8. [Troubleshooting](#8-troubleshooting)
9. [Limitations and roadmap](#9-limitations-and-roadmap)
10. [How the project grew](#10-how-the-project-grew)

---

## 1. Quick start

### 1.1 Install

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Optional extras:

| Extra | What it adds | How |
|---|---|---|
| **Ollama** + `qwen3:4b` | Local AI used when OpenAI is unavailable (or the only AI, without a key) | Install from ollama.com, then `ollama pull qwen3:4b` |
| Vision model | Describes pictures (Level 3 image understanding) | Admin page → Models (downloads it for you), or `/model qwen3.5:4b`; see [MODELS.md](MODELS.md) |
| **Tesseract** | Reads text in images and scanned PDFs (OCR) | Windows: UB Mannheim installer · Linux: `apt install tesseract-ocr` |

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

Terminal chat words: `help`, `tools`, `files`, `history`, `clear`, `role`, `role batman`, `roles`,
`whoami`, `memory on|off`, `privacy`, `quit`. Start options: `--ask`, `--role` (e.g. `--role spiderman`),
`--no-memory`, `--no-welcome`.

### 2.4 Roles and the avatar

Give the assistant any role, such as "a patient maths teacher", "a cheerful pirate captain" or
"a tax lawyer". It answers in that voice, and its avatar is chosen from 25 themes:
assistant (robot), teacher, professor, pirate, doctor, nurse, chef, scientist, detective,
wizard, astronaut, lawyer, artist, musician, coach, programmer, accountant, king, queen, ninja,
superhero, farmer, writer, Santa and student.

Words that name a **person** beat **topic** words, so "a *tax lawyer*" gives the lawyer theme.
Otherwise the earliest keyword wins, so "a *pirate* who teaches maths" gives the pirate.

To see every look, run `python -m toolbox.avatar` and open `Output_Files/avatar_gallery.html`.

In the web app the **page look** follows the role as well (see [§3.19](#319-page-looks-that-follow-the-role)):
*Settings → Page look: Match my role / Standard* and *Text size: Small … Extra large*.

**Ready-made roles.** The sidebar's *Persona* box has three groups:

| Group | Roles |
|---|---|
| **Everyday** | the 25 avatar roles above, plus travel guide, career coach, storyteller, historian and yoga instructor |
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
| **Chat** | signed-in users | the assistant: questions, tools, files, roles, quick commands; token meter in the sidebar |
| **My account** | signed-in users | allowance, tokens per day (input/output), per model, **request more tokens**, profile and look, password, earlier conversations |
| **Admin** | admins | usage dashboard, **approve / reject token requests**, manage accounts (allowance, suspend, admin), **Models** (defaults, allowed models, picture model, downloads), audit log, e-mail status and outbox |

### 2.6 Choosing the AI model

**Which model?** In the benchmark ([MODELS.md](MODELS.md)) every OpenAI candidate answered all 8 test
tasks correctly, so the cheapest wins: **`gpt-6-luna`** (about $0.0002 per question) is the default.
On this computer (GTX 1650, 4 GB) the local model is **`qwen3:4b-instruct`**: about **10 s per question**
in the app (1 s for a plain reply), because it has no hidden "thinking". The thinking edition `qwen3:4b`
needed 98 s per question. `qwen3.5:4b` (8/8, about 18 s) also understands pictures and is used with its
thinking switched off. See [§3.22](#322-fast-local-models).

**Web app – sidebar "🧠 AI model":**
- *Use:* **Automatic** (OpenAI first, the local model when OpenAI is not available), **OpenAI** or **Ollama**.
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

**Web app:** sidebar → **⬇️ Download chat** → pick a format → **Prepare file** → **Download**.
Saved conversations: **My account → History** → *⬇️ Download this conversation*.
**Terminal:** `/export pdf`, `/export docx`, `/export xlsx` … – the file is saved in `Output_Files/`
(git-ignored), e.g. `Output_Files/assistant5_chat_20261221_1402.pdf`.

| Format | What you get |
|---|---|
| Word `.docx` | title band in the role's colour, coloured names, QR codes as pictures |
| PDF `.pdf` | the same in a PDF (bundled DejaVu font: accents, Greek and maths symbols print; emoji are dropped) |
| Excel `.xlsx` | one row per message (#, time, who, message), QR codes beside their row |
| PowerPoint `.pptx` | a title slide in the role's colours, then one slide per message |
| Web page `.html` | the chat in the role's look; formulas drawn with KaTeX |
| Markdown / text / CSV / JSON | for notes, other programs and data work |
| PNG / JPEG | A4-shaped pictures in the role's look; a long chat comes as a `.zip` of pages |

- **Generated passwords, PINs and Wi-Fi QR codes are left out** by default (replaced by
  "[generated password or PIN left out]"). Untick *Leave out generated passwords and PINs* (web) or add
  `--with-secrets` (terminal) to keep them. Saved conversations never contain them at all.
- **Formulas** become readable text (`x² + y²`, `√2`, `a/b`) except in the HTML file, which keeps them.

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
        CALC["calculator + maths library<br/>496 operations"]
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
├── app_pages/                the other pages: sign_in.py · account.py · admin.py
├── webui/session.py          the signed-in user: preferences, page look, account box, sign-out
├── webui/models.py           the 🧠 AI model picker, download progress, Admin → Models tab
├── webui/downloads.py        the "⬇️ Download chat" box (Chat page and My account → History)
├── share_app.py              public link (Cloudflare quick tunnel) + clean project zip
├── notebooks/                run_on_colab.ipynb · run_on_databricks.py
├── app.yaml                  Databricks Apps configuration
├── SHARING.md                how to share the app (5 ways), e-mail and database setup
├── toolbox/                  reusable tools - every function returns data, never prints
│   ├── calculator.py         quick maths + access to the maths library
│   ├── maths/                496 operations: primary school → university → AI/ML (34 topic modules)
│   ├── world_clock.py        time in cities, conversions
│   ├── password_generator.py passwords, presets, PINs, complex/pattern passcodes, QR & Wi-Fi QR codes
│   ├── dice.py               fair dice, probabilities
│   ├── document_reader.py    PDF, Word, Excel, PowerPoint, OpenDocument, e-mail, EPUB, HTML, text, code …
│   ├── document_search.py    chunking + BM25 search with citations
│   ├── image_reader.py       96 image formats: facts/EXIF/GPS, OCR, vision model (+ cache)
│   ├── ai_provider.py        OpenAI → Ollama chain: failover, cooldown, usage, spending guard
│   ├── tool_learning.py      learn new tools: design → code → check → sandbox test → review → save
│   ├── learned/              tools the assistant has learned (created on first save)
│   ├── avatar.py             the illustrated SVG avatar: 25 themes × 7 expressions
│   ├── database.py           SQLite / Postgres: 14 tables, users, codes, quotas, usage, conversations …
│   ├── activity.py           Recorder: writes conversations, tool calls, files and tokens (no secrets)
│   ├── auth.py               accounts: scrypt passwords, e-mailed codes, lockouts, Google sign-in
│   ├── mailer.py             SMTP e-mail (Gmail) or the outbox folder; background sending
│   ├── quotas.py             token allowance guard, renewal requests, admin decisions
│   ├── parallel.py           order-keeping thread / process maps
│   ├── formatting.py         readable maths: LaTeX for the web, Unicode text for the terminal
│   ├── role_themes.py        25 page looks (+ 20 hero looks) with WCAG contrast checks
│   ├── personas.py           20 superheroes (persona, colours, fonts, motto) + 5 extra everyday roles
│   ├── hero_themes.py        hero looks: original emblems, logos, background patterns, tab icons, header
│   ├── chat_export.py        download a chat: DOCX, PDF, XLSX, PPTX, HTML, MD, TXT, CSV, JSON, PNG, JPEG
│   ├── model_catalog.py      20 OpenAI + 20 Ollama models: prices, how to call them, GPU fit, recommendations
│   ├── model_policy.py       who may use which model, starting model, admin model settings
│   ├── ollama_manager.py     the local Ollama server: start it, list, plan and download models (progress, resume)
│   └── errors.py             ToolboxError
├── tests/                    27 offline test suites + run_all.py; live/ tests use the real AI + the model benchmark
├── MODELS.md                 the AI models: recommendations, official prices, benchmark results, local models
├── Input_Files/              your files for the terminal assistant (guide inside)
├── Output_Files/             saved QR codes, avatar gallery, chats saved with /export (git-ignored)
├── assets/fonts/             DejaVu Sans (free licence) for PDF and picture downloads
├── data/                     assistant5.db, outbox/ (unsent e-mails), auth_secret.key - never committed
├── Archive/                  the earlier assistants (zip), kept locally - not published (.gitignore)
├── .streamlit/               config.toml (theme, limits) · secrets.toml.example
├── requirements.txt          exact tested package versions (requirements-dev.txt adds test tools)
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
    ATT --> P2["pages: Chat · My account"]
    P2 --> ADM{"admin?"}
    ADM -- yes --> P3["+ Admin"]
    P1 & P2 & P3 --> NAV["st.navigation(position='top') → page.run()"]
```

Pages are files in `app_pages/` (Sign in, My account, Admin) plus the Chat page (a function in
`app.py`). Shared helpers live in `webui/session.py`: starting and ending a session, preferences that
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
Neon database). Tables are created on first use.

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

There are 25 looks – one per avatar theme (warm oranges and a script heading for the chef, a dark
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
([MODELS.md](MODELS.md)): `qwen3:4b-instruct` 9.5 s per question (7/8 – one right answer written in words),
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

## 4. Configuration

Settings are read from `.env`, the environment, and, for the web app, `.streamlit/secrets.toml`,
which overrides `.env`. Copy `.streamlit/secrets.toml.example` to start.

| Setting | Default | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | – | OpenAI key; without it only Ollama is used |
| `OPENAI_MODEL` | *(auto)* | A specific model; empty = cheapest capable one the account can use |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible server |
| `PROVIDER_ORDER` | `openai,ollama` | Order to try |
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
| `MAIL_FROM`, `MAIL_FROM_NAME` | `SMTP_USER`, `Assistant 5` | Sender shown in e-mails |
| `APP_URL` | – | The app's public address, mentioned in e-mails (`share_app.py` sets it) |
| `MAIL_OUTBOX_DIR` | `data/outbox` | Where e-mails go while SMTP is not set up |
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
| Unsafe HTML in answers | Model output is rendered as Markdown only; visitor-controlled text is HTML-escaped |
| Secrets in downloaded chats | Generated passwords, PINs and Wi-Fi QR codes are left out of downloads by default; Excel cells never run as formulas; HTML downloads escape every message |

**Your OpenAI key:** if it was ever shared (in a chat, screenshot or e-mail), create a new one at
platform.openai.com, delete the old one, and update `.env`.

---

## 6. Testing

```bash
pip install -r requirements-dev.txt
python tests/run_all.py                 # all 27 suites, about 4 minutes, no network or AI needed
python tests/run_all.py app avatar      # only suites whose names contain these words
```

| Suite | Covers |
|---|---|
| `test_image_reader` | 17 formats written and read back, EXIF/GPS, SVG, bombs, vision cache |
| `test_document_reader` | every reader on real sample files, e-mail attachments, safety |
| `test_document_search` | stemming, BM25 ranking, citations, context packing, refresh, summaries |
| `test_assistant5` | privacy masking, tool selection, file tools, quick commands, scripted chats |
| `test_standalone` | no old assistant needed; results identical to the archived `assistant_4` (when the local archive exists) |
| `test_tool_learning` | 30+ attacks on both sandbox layers, learning with a fake model, review, tamper detection |
| `test_learning_chat` | `/learn`, the hint, approval, `/learned` inside the chat |
| `test_ai_provider` | every error type, failover, cooldown, model choice, usage, spending guard, key masking |
| `test_chain_chat` | the provider chain inside the chat |
| `test_web_engine` | events, per-visitor isolation, questions without files, many mixed files, "Ask about" |
| `test_avatar` | all 175 theme × expression drawings, role detection, injection safety, PNG |
| `test_app` | the Streamlit app via `AppTest`: chat, roles, uploads, sources, filter, isolation, sign-in, saved chats and tokens, used-up allowance, rate limit |
| `test_database` | tables, users, codes, atomic usage + quota (20 threads at once), renewals, Recorder secret scrubbing, chain hooks, terminal recording |
| `test_auth` | password hashing and rules, sign-up/confirm, OTP, reset, lockout, enumeration, Google, admins, SMTP (fake server), outbox |
| `test_quotas` | allowance levels, the guard on a real chain (nothing spent after the stop), renewals, admin decisions, e-mails, `/tokens` |
| `test_parallel` | per-request state from parallel threads, ordered results, parallel tools/OCR/files (threads and processes), health checks, Ollama limit |
| `test_formatting` | LaTeX → web and terminal forms, the reported example, prices, code untouched, prompt rule, terminal output |
| `test_role_themes` | WCAG maths, all 25 looks, CSS, the look following the role in the app, text size, standard mode |
| `test_web_accounts` | the pages as a user: sign-up + code, OTP, reset, sign-out, My account (request, preferences, password), Admin (approve, suspend) |
| `test_share_app` | public-link helpers with stand-in programs, the clean zip, the Colab/Databricks notebooks, `app.yaml`, `SHARING.md`, busy ports |
| `test_model_catalog` | all 40 models, official prices, overrides, how each is called, GPU fit (4 GB / 24 GB / no GPU), recommendations, labels |
| `test_model_calls` | reasoning_effort, the Responses translator both ways, self-repair with OpenAI's real error texts, set_model |
| `test_ollama_manager` | a fake Ollama server: status, plan, download progress, errors, one at a time, cancel, ensure, delete |
| `test_model_picker` | model rules, the database upgrade from schema 1, the sidebar picker and Admin → Models (users, admins, downloads) |
| `test_terminal_model` | `/model`, `/model list`, switching, download y/n with progress bar, `--model`, web refusal |
| `test_heroes` | all 20 heroes (names, aliases, persona, contrast, fonts, patterns, emblems, logos, tab icons, header), extra roles, the system prompt, the grouped picker in the app |
| `test_chat_export` | every format read back with its own library, secrets left out / kept, formulas as text, QR pictures, emoji, zip of pages, hero colours, terminal `/export`, web download box and History |

Live tests (`tests/live/`, they use your real key / Ollama): `live_web_app.py` (the whole web app),
`live_model_switch.py` (every way of calling OpenAI models), `live_ollama_download.py` (a real download with
cancel and resume) and `live_model_benchmark.py` (the benchmark behind [MODELS.md](MODELS.md)).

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

All of this is explained step by step in **[SHARING.md](SHARING.md)**:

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
`.streamlit/secrets.toml.example` and [SHARING.md](SHARING.md)). It needs `Authlib` (in
`requirements.txt`) and a fixed address, so it does not work on random `share_app.py` links.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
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
| "Ollama is not installed on this computer" | Install it from ollama.com/download; the app starts it and downloads models itself |
| The hero look does not appear | *Settings → Page look* must be *Match my role*, and *Look* (avatar) must be *Automatic*; a hand-picked avatar look wins |
| "The PDF font is missing" | Restore `assets/fonts/DejaVuSans.ttf` and `DejaVuSans-Bold.ttf` (from the project or dejavu-fonts.github.io) |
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

Every earlier feature lives on in `assistant_5.py`: `--ask` (hello_ai), `memory off` (assistant),
memory (assistant_2), roles (assistant_3) and all tools and commands (assistant_4).
