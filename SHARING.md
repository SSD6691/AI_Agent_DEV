# Sharing Assistant 5 with other people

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

## Before you share (checklist)

1. **`ADMIN_EMAILS`** – your e-mail, so your account becomes an admin when you sign in.
2. **`AUTH_SECRET`** – long random text (`python -c "import secrets; print(secrets.token_urlsafe(48))"`).
3. **E-mail** (see [Setting up e-mail](#setting-up-e-mail-gmail)) – otherwise sign-in codes are only saved in
   `data/outbox` on the server and your visitors cannot receive them.
4. **`DEFAULT_TOKEN_QUOTA`** – tokens for each new account (default 100000).
5. On <https://platform.openai.com> set a **monthly budget** for the key as a second safety net.
6. Never share `.env` or `.streamlit/secrets.toml` – they hold your keys. (`git` ignores them, and
   `python share_app.py --zip` leaves them out.)

---

## 1. Quick public link (`share_app.py`)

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

## 2. Permanent: Streamlit Community Cloud + Neon Postgres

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

## 3. Google Colab

1. On your computer: `python share_app.py --zip` → makes `assistant5_project.zip` (no keys, no personal files,
   no database) next to the project folder. Or push the project to GitHub.
2. Open <https://colab.research.google.com> → *Upload* → `notebooks/run_on_colab.ipynb`.
3. Add your keys as Colab **Secrets** (🔑 icon): `OPENAI_API_KEY`, and ideally `ADMIN_EMAILS`, `DATABASE_URL`,
   `SMTP_USER`, `SMTP_PASSWORD`. Switch on *Notebook access*.
4. Run the cells in order. Step 4 prints the public link.

Colab stops idle runtimes; then the link stops too. Without `DATABASE_URL` the data is lost when that happens.

---

## 4. Databricks notebook

1. Put the project in the workspace (*Workspace → Create → Git folder*, or import and unzip the zip).
2. Store keys in a secret scope named `assistant5` (key names as in the notebook).
3. Open `notebooks/run_on_databricks.py` on a **classic all-purpose cluster** (not serverless) and run it.
   Step 4 shows a workspace link (driver proxy – workspace users only); step 5 adds an optional public link.

---

## 5. Databricks Apps

`app.yaml` in the project folder is ready for Databricks Apps:
1. *Compute → Apps → Create app → Custom*, source = the project folder.
2. Add app resources of type **Secret** with the keys `openai-api-key`, `database-url`, `auth-secret`
   (or delete the matching lines in `app.yaml`), and set `ADMIN_EMAILS` in `app.yaml`.
3. Deploy. Databricks installs `requirements.txt` and starts Streamlit on the right port.
Tesseract is not available there, so text in pictures is not read. Use `DATABASE_URL` (Neon or Databricks
Lakebase Postgres), because the app's disk is temporary.

---

## Setting up e-mail (Gmail)

Sign-up codes, one-time sign-in codes, password resets and token notifications are e-mailed.
1. Google Account → *Security* → turn on **2-Step Verification**.
2. Google Account → *Security* → **App passwords** → create one (e.g. "Assistant 5") → copy the 16 letters.
3. Set `SMTP_USER` = your Gmail address and `SMTP_PASSWORD` = those 16 letters (in `.env`, the secrets, or Colab
   / Databricks secrets). Your normal Gmail password does **not** work here.
4. Admin page → *E-mail* → *Send me a test e-mail*.

Until e-mail is set up, codes are saved in `data/outbox` (visible on the Admin page). For testing on your own
computer only, `SHOW_CODES_WITHOUT_EMAIL=true` shows codes on screen.

---

## Letting someone run it on their own computer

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
