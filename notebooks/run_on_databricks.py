# Databricks notebook source
# MAGIC %md
# MAGIC # Run Assistant 5 on Databricks
# MAGIC
# MAGIC This notebook runs the **Assistant 5 web app** (Streamlit) on the driver of a Databricks cluster and gives
# MAGIC you a link to it. It is an alternative to running the app on your own computer.
# MAGIC
# MAGIC **Two ways to open the app**
# MAGIC * **Workspace link** (driver proxy) – only people who can use this workspace and cluster can open it.
# MAGIC * **Public link** (Cloudflare quick tunnel, step 5) – anyone with the link; needs outbound internet from the cluster.
# MAGIC
# MAGIC For a permanent, managed deployment use **Databricks Apps** with the `app.yaml` in the project folder
# MAGIC (see the README, Appendix A).
# MAGIC
# MAGIC **Before you start**
# MAGIC 1. Put the project in your workspace: *Workspace → Create → Git folder* (your repository), or import the zip made
# MAGIC    with `python share_app.py --zip` and unzip it. This notebook must stay in the project's `notebooks` folder.
# MAGIC 2. Use a **classic (all-purpose) cluster** – serverless compute has no driver proxy and no `apt-get`.
# MAGIC 3. Store your keys in a Databricks secret scope (Databricks CLI):
# MAGIC    ```
# MAGIC    databricks secrets create-scope assistant5
# MAGIC    databricks secrets put-secret assistant5 OPENAI_API_KEY
# MAGIC    databricks secrets put-secret assistant5 DATABASE_URL        (optional: Neon / Lakebase Postgres)
# MAGIC    databricks secrets put-secret assistant5 SMTP_PASSWORD       (optional: Gmail App Password)
# MAGIC    ```
# MAGIC    Other optional keys: `ADMIN_EMAILS`, `SMTP_USER`, `AUTH_SECRET`, `OPENAI_MODEL`, `DEFAULT_TOKEN_QUOTA`.
# MAGIC
# MAGIC Without `DATABASE_URL` accounts and history are stored on the driver and **lost when the cluster stops**.

# COMMAND ----------

# MAGIC %md ## 1. Install the packages

# COMMAND ----------

# MAGIC %pip install -q -r ../requirements.txt

# COMMAND ----------

dbutils.library.restartPython()  # noqa: F821  (dbutils exists inside Databricks)

# COMMAND ----------

# MAGIC %md ## 2. (Optional) Tesseract, so the app can read text in pictures and scanned PDFs

# COMMAND ----------

# MAGIC %sh
# MAGIC sudo apt-get -qq update > /dev/null && sudo apt-get -qq install -y tesseract-ocr > /dev/null && echo "Tesseract installed" || echo "Tesseract could not be installed - picture text reading stays off"

# COMMAND ----------

# MAGIC %md ## 3. Read your keys from the secret scope
# MAGIC Only the *names* of the secrets that were found are printed – never the values.

# COMMAND ----------

import os
import secrets
import sys

SCOPE = "assistant5"
NAMES = ["OPENAI_API_KEY", "OPENAI_MODEL", "ADMIN_EMAILS", "DATABASE_URL", "AUTH_SECRET",
         "SMTP_USER", "SMTP_PASSWORD", "SMTP_HOST", "SMTP_PORT", "DEFAULT_TOKEN_QUOTA"]
PROJECT = os.path.abspath("..")             # this notebook lives in <project>/notebooks

found = []
for name in NAMES:
    try:
        value = dbutils.secrets.get(scope=SCOPE, key=name)  # noqa: F821
    except Exception:                                       # scope or key missing
        value = None
    if value:
        os.environ[name] = value
        found.append(name)
if "AUTH_SECRET" not in os.environ:
    os.environ["AUTH_SECRET"] = secrets.token_urlsafe(48)
print("Project folder:", PROJECT)
print("Secrets found:", ", ".join(found) or "none")
if "OPENAI_API_KEY" not in found:
    print("WARNING: OPENAI_API_KEY is missing - the app opens, but the AI cannot answer.")
if "DATABASE_URL" not in found:
    print("Note: no DATABASE_URL - accounts and history are lost when the cluster stops.")

# COMMAND ----------

# MAGIC %md ## 4. Start the app and open the workspace link

# COMMAND ----------

sys.path.insert(0, PROJECT)
os.chdir(PROJECT)
import share_app  # noqa: E402

PORT = 8501
context = dbutils.notebook.entry_point.getDbutils().notebook().getContext()  # noqa: F821
host = spark.conf.get("spark.databricks.workspaceUrl")  # noqa: F821
org_id = context.tags().get("orgId").get()
cluster_id = context.clusterId().get()
workspace_url = f"https://{host}/driver-proxy/o/{org_id}/{cluster_id}/{PORT}/"

# The driver proxy serves the app under a path and handles its own security, so Streamlit's
# cross-site checks are switched off for this copy (the app's own sign-in still protects it).
app = share_app.start_app(PORT, app_url=workspace_url, command=[
    sys.executable, "-m", "streamlit", "run", os.path.join(PROJECT, "app.py"), "--server.port", str(PORT),
    "--server.address", "0.0.0.0", "--server.headless", "true", "--browser.gatherUsageStats", "false",
    "--server.enableCORS", "false", "--server.enableXsrfProtection", "false"])
if share_app.wait_until_ready(PORT, timeout=180):
    displayHTML(f'<h3>Assistant 5 is running</h3><p><a href="{workspace_url}" target="_blank">'  # noqa: F821
                f"Open the app (workspace users only)</a></p><p>{workspace_url}</p>")
else:
    print("The app did not start. Run it by hand to see why:  %sh python -m streamlit run ../app.py")

# COMMAND ----------

# MAGIC %md ## 5. (Optional) A public link for people outside the workspace
# MAGIC Opens a Cloudflare quick tunnel. The link changes every time and works while the cluster runs.

# COMMAND ----------

if not share_app.find_cloudflared():
    share_app.download_cloudflared()
tunnel, public_url = share_app.start_tunnel(PORT)
displayHTML(f'<h3>Public link</h3><p><a href="{public_url}" target="_blank">{public_url}</a></p>'  # noqa: F821
            "<p>Visitors sign in with their own account; each account has a token allowance.</p>")

# COMMAND ----------

# MAGIC %md ## 6. Sign-in codes while e-mail is not set up
# MAGIC Without `SMTP_USER` / `SMTP_PASSWORD` codes are saved in `data/outbox` instead of being sent.

# COMMAND ----------

from toolbox import mailer  # noqa: E402

for message in mailer.read_outbox(5):
    print(message["to"], "|", message["subject"])

# COMMAND ----------

# MAGIC %md ## 7. Stop the app (and the public link)

# COMMAND ----------

share_app.stop(app)
if "tunnel" in globals():
    share_app.stop(tunnel)
print("Stopped.")
