"""
toolbox package

A collection of small, reusable tools designed to be imported and called by
other scripts (for example an AI assistant that uses tools).

Modules:
    avatar             - the assistant's illustrated SVG avatar: ~25 role themes and
                         expressions that follow what the agent is doing.
    ai_provider        - connects to AI models: OpenAI first, a local Ollama model
                         as the automatic fallback; usage counting, spending guard.
    calculator         - basic to advanced maths: arithmetic, algebra,
                         logarithms, trigonometry, statistics, calculus,
                         Fourier transforms and a safe formula evaluator.
    world_clock        - current time in major timezones and time conversion.
    password_generator - cryptographically secure passwords (numeric, alpha,
                         alphanumeric, hex, full or custom characters), PINs,
                         complex passcodes, pattern passcodes, passphrases,
                         QR codes (also Wi-Fi QR codes) and a strength checker.
    dice               - fair dice rolls (two six-sided dice by default).
    image_reader       - reads every common image format (PNG, JPEG, HEIC, WebP,
                         TIFF, GIF, camera RAW, SVG, ...): facts and EXIF/GPS,
                         text via OCR, and descriptions from a vision AI model.
    document_reader    - reads the files in Input_Files (PDF, Word, Excel, CSV,
                         PowerPoint, OpenDocument, RTF, EPUB, e-mail, HTML, text,
                         data, code and images) into sections with locations.
    document_search    - BM25 keyword search over those documents: the passages
                         that answer a question, with citations (file, page).
    tool_learning      - lets the assistant learn new tools: the AI writes a small
                         tool, it is safety-checked, tested in a sandbox and saved
                         (after approval) in toolbox/learned/.
    database           - stores everything in a database (SQLite file data/assistant5.db,
                         or Postgres via DATABASE_URL): users, login codes, token usage
                         (input/output/total) and quotas, renewal requests, conversations,
                         messages, tool calls, uploaded files, learned tools, audit log.
    activity           - Recorder: writes one user's conversation, tool calls and token
                         usage to the database (generated secrets are never stored).
    auth               - user accounts: sign up with e-mail + code, password sign-in,
                         one-time code (OTP) sign-in, forgot/reset/change password,
                         Google sign-in; lockouts and rate limits.
    quotas             - token allowance per account: stops AI calls when it is used up,
                         renewal requests, admin approve/reject, e-mail notifications.
    parallel           - order-keeping thread/process maps used where parallel work
                         clearly helps (file parsing, OCR, tool calls, health checks).
    formatting         - readable maths in AI answers: LaTeX drawn properly in the web
                         app, plain Unicode text (x², √16, 275625/525) in the terminal.
    role_themes        - page looks that follow the assistant's role (25 colour/font
                         palettes, all checked for WCAG contrast) and the text size.
    model_catalog      - the AI models users can choose (OpenAI + Ollama): official prices,
                         how to call each one, capabilities, fit on this computer, recommendations.
    model_policy       - who may use which AI model, the starting model of a session, the
                         admin's model settings (defaults, allowed models, picture model).
    ollama_manager     - the local Ollama server: start it, list models, plan and download
                         models with progress (one at a time, cancel/resume), delete models.
    mailer             - sends e-mails (codes, notifications) over SMTP such as Gmail,
                         or saves them to an outbox folder while e-mail is not set up.
    languages/         - the 22 Indian languages and the world languages: names, scripts,
                         automatic language detection, transliteration between scripts
                         (Devanagari, Tamil, Ol Chiki, Meetei Mayek, Urdu ...), native digits,
                         numbers in words, and the Noto fonts for every script.

Shared rules:
    - Functions RETURN values (numbers, strings, lists, dicts); they never
      print or ask for input. Results are JSON-friendly.
    - Invalid input raises ToolboxError with a clear message.

Example:
    from toolbox import calculator, world_clock, password_generator, dice, ToolboxError

    try:
        print(calculator.evaluate("2 * sin(pi / 6) + sqrt(16)"))   # 5.0
        print(world_clock.get_time("Tokyo"))
        print(password_generator.generate_password(20)["password"])
        print(dice.roll_two_dice())
    except ToolboxError as error:
        print("Tool error:", error)
"""

from .errors import ToolboxError

# The assistant's name, shown everywhere in the web app, the terminal, downloads and e-mails.
# "विद्यावर्धिनी सखा" (Vidyāvardhinī Sakhā) = "the friend who grows knowledge".
APP_NAME = "विद्यावर्धिनी सखा"
APP_NAME_LATIN = "Vidyavardhini Sakha"          # for places that need plain Latin letters (file names, logs)

# The tool modules are loaded when first imported, e.g. "from toolbox import dice".
# (Not importing them here keeps "python -m toolbox.dice" demos warning-free.)
__all__ = ["APP_NAME", "APP_NAME_LATIN", "ToolboxError", "ai_provider", "avatar", "calculator", "dice", "document_reader", "document_search", "image_reader", "password_generator", "tool_learning", "world_clock"]
