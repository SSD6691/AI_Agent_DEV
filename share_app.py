"""
share_app.py

Share the web app (app.py) with other people through a public link - in one command.

    python share_app.py              start the app and a public https link to it
    python share_app.py --download   the same, downloading cloudflared first if it is missing
    python share_app.py --no-app     only open a link to an app that is already running
    python share_app.py --zip        make a clean zip of the project (to upload to Google Colab or
                                     Databricks, or to send to someone) - no secrets inside

How the link works
  - It uses a Cloudflare "quick tunnel" (the free cloudflared program, no account needed): your
    computer keeps running the app, and Cloudflare gives a random address such as
    https://silly-words-1234.trycloudflare.com that forwards to it. Anyone with the link can open
    the app while this script runs; press Ctrl+C to stop both the app and the link.
  - The app is started with APP_URL set to that address, so e-mails (sign-in codes, token
    notifications) mention the right link.
  - Visitors must still sign in with their own account, and every account has a token
    allowance - your OpenAI credit is protected. The link changes every time.
  - "Sign in with Google" needs a fixed address registered at Google, so it does not work on
    these random links (password and e-mail-code sign-in do).

For a permanent address use Streamlit Community Cloud (see the README, Appendix A); to run the app on
someone else's machine use notebooks/run_on_colab.ipynb or notebooks/run_on_databricks.py.

Main functions (all return values; problems raise ShareError with a clear message):
  find_cloudflared()                          -> path or None
  download_cloudflared(folder)                -> path of the downloaded program
  start_tunnel(port, command=None, timeout)   -> (process, public_url)
  start_app(port, app_url, command=None)      -> process
  wait_until_ready(port, timeout)             -> bool
  package_project(target)                     -> {"path", "files", "bytes"}
  extract_url(text)                           -> the trycloudflare address in a line, or None
"""

import argparse
import os
import platform
import re
import shutil
import socket
import stat
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
CACHE_FOLDER = PROJECT_ROOT / ".cache"
DEFAULT_PORT = 8501
URL_PATTERN = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
RELEASES = "https://github.com/cloudflare/cloudflared/releases/latest/download/"
DOWNLOADS = {                                       # (system, machine) -> release file name
    ("windows", "amd64"): "cloudflared-windows-amd64.exe", ("windows", "x86_64"): "cloudflared-windows-amd64.exe",
    ("windows", "arm64"): "cloudflared-windows-arm64.exe",
    ("linux", "x86_64"): "cloudflared-linux-amd64", ("linux", "amd64"): "cloudflared-linux-amd64",
    ("linux", "aarch64"): "cloudflared-linux-arm64", ("linux", "arm64"): "cloudflared-linux-arm64",
    ("darwin", "x86_64"): "cloudflared-darwin-amd64.tgz", ("darwin", "arm64"): "cloudflared-darwin-arm64.tgz",
}
INSTALL_HINT = ("Install cloudflared:  Windows: winget install --id Cloudflare.cloudflared   "
                "macOS: brew install cloudflared   Linux: see https://developers.cloudflare.com/"
                "cloudflare-one/connections/connect-networks/downloads/  - or run: python share_app.py --download")
# Never put these in a zip that is shared (secrets, personal files, local data, caches)
ZIP_EXCLUDE_DIRS = {".venv", "venv", "__pycache__", ".cache", "Archive", ".git", ".idea", ".vscode",
                    "Input_Files", "node_modules", ".pytest_cache"}
ZIP_EXCLUDE_TOP_DIRS = {"data"}        # only the project's own data/ folder (toolbox/anuvada/data is code data)
ZIP_EXCLUDE_FILES = {".env", "secrets.toml", "avatar_gallery.html"}
ZIP_EXCLUDE_SUFFIXES = {".pyc", ".db", ".db-wal", ".db-shm", ".key", ".log", ".zip"}


class ShareError(Exception):
    """
    Sharing could not be started (no cloudflared, tunnel or app did not start, ...).

    Inputs (constructor):
        message (str): What went wrong and what to do.

    Output:
        The exception object.
    """


def extract_url(text):
    """
    Find the public trycloudflare address in a line printed by cloudflared.

    Inputs:
        text (str): One line of output.

    Returns:
        str | None: The https address, or None.
    """
    found = URL_PATTERN.search(str(text or ""))
    return found.group(0) if found else None


def find_cloudflared():
    """
    Find the cloudflared program (on the PATH, or downloaded earlier into .cache/).

    Inputs:
        None.

    Returns:
        str | None: Its path, or None when it is not installed.
    """
    found = shutil.which("cloudflared")
    if found:
        return found
    for name in ("cloudflared.exe", "cloudflared"):
        candidate = CACHE_FOLDER / name
        if candidate.is_file():
            return str(candidate)
    return None


def download_cloudflared(folder=CACHE_FOLDER):
    """
    Download the official cloudflared program from Cloudflare's GitHub releases into a folder.

    Inputs:
        folder (Path): Where to save it (default .cache/ in the project, which git ignores).

    Returns:
        str: The path of the program.

    Raises:
        ShareError: If this system is not supported or the download fails.
    """
    system, machine = platform.system().lower(), platform.machine().lower()
    asset = DOWNLOADS.get((system, machine))
    if not asset:
        raise ShareError(f"No cloudflared download is known for {system}/{machine}. {INSTALL_HINT}")
    if asset.endswith(".tgz"):
        raise ShareError("On macOS please install cloudflared with: brew install cloudflared")
    folder = Path(folder)
    target = folder / ("cloudflared.exe" if system == "windows" else "cloudflared")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        print(f"Downloading cloudflared ({asset}) from GitHub ...")
        with urllib.request.urlopen(RELEASES + asset, timeout=120) as response, open(target, "wb") as out:
            shutil.copyfileobj(response, out)
        if system != "windows":
            target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except (OSError, urllib.error.URLError) as error:
        raise ShareError(f"cloudflared could not be downloaded ({error}). {INSTALL_HINT}") from None
    return str(target)


def _read_lines(stream, sink):
    """
    Copy a process's output lines into a list (runs in a background thread).

    Inputs:
        stream (file): The process output.
        sink (list):   Receives the lines.

    Returns:
        None.
    """
    try:
        for line in iter(stream.readline, ""):
            sink.append(line.rstrip())
    except (OSError, ValueError):
        pass


def start_tunnel(port, command=None, timeout=60):
    """
    Start a Cloudflare quick tunnel to http://localhost:<port> and wait for its public address.

    Inputs:
        port (int):            The local port of the app.
        command (list | None): The program to run (default: cloudflared tunnel --url ...); tests pass a stand-in.
        timeout (float):       Seconds to wait for the address.

    Returns:
        tuple[subprocess.Popen, str]: (the running tunnel, its https address)

    Raises:
        ShareError: If cloudflared is missing, stops, or prints no address in time.
    """
    if command is None:
        program = find_cloudflared()
        if not program:
            raise ShareError(f"cloudflared is not installed. {INSTALL_HINT}")
        command = [program, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{int(port)}"]
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   encoding="utf-8", errors="replace", bufsize=1)
    except OSError as error:
        raise ShareError(f"cloudflared could not be started ({error}). {INSTALL_HINT}") from None
    lines = []
    threading.Thread(target=_read_lines, args=(process.stdout, lines), daemon=True).start()
    deadline = time.time() + timeout
    while time.time() < deadline:
        for line in list(lines):
            url = extract_url(line)
            if url:
                return process, url
        if process.poll() is not None:
            break
        time.sleep(0.2)
    stop(process)
    tail = "\n".join(lines[-8:])
    raise ShareError(f"The tunnel did not give a public address within {timeout} s.\n{tail}")


def start_app(port, app_url=None, command=None):
    """
    Start the Streamlit app (app.py) on a local port, telling it its public address.

    Inputs:
        port (int):            The port.
        app_url (str | None):  The public address (becomes APP_URL for e-mails).
        command (list | None): The program to run (default: this Python running streamlit).

    Returns:
        subprocess.Popen: The running app.

    Raises:
        ShareError: If it cannot be started.
    """
    environment = dict(os.environ)
    if app_url:
        environment["APP_URL"] = app_url
    command = command or [sys.executable, "-m", "streamlit", "run", str(PROJECT_ROOT / "app.py"),
                          "--server.port", str(int(port)), "--server.headless", "true",
                          "--browser.gatherUsageStats", "false"]
    try:
        return subprocess.Popen(command, cwd=str(PROJECT_ROOT), env=environment)
    except OSError as error:
        raise ShareError(f"The app could not be started ({error}). Is Streamlit installed? "
                         "pip install -r requirements.txt") from None


def port_is_free(port):
    """
    Whether nothing is listening on a local port yet (so the app can use it).

    Inputs:
        port (int): The port.

    Returns:
        bool: True when the port is free.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        try:
            return probe.connect_ex(("127.0.0.1", int(port))) != 0
        except OSError:
            return True


def free_port(preferred, tries=20):
    """
    The preferred port if it is free, otherwise the next free one.

    Inputs:
        preferred (int): The port to try first.
        tries (int):     How many ports to try.

    Returns:
        int: A free port.

    Raises:
        ShareError: If no free port is found.
    """
    for port in range(int(preferred), int(preferred) + tries):
        if port_is_free(port):
            return port
    raise ShareError(f"Ports {preferred}-{preferred + tries - 1} are all in use. Close other Streamlit apps "
                     "(or another share_app.py window) and try again.")


def wait_until_ready(port, timeout=90, process=None):
    """
    Wait until the app answers its health check.

    Inputs:
        port (int):                        The port.
        timeout (float):                   Seconds to wait.
        process (subprocess.Popen | None): The app's process; if it stops, waiting ends at once
                                           (so another program on the port is never mistaken for the app).

    Returns:
        bool: True when the app is ready.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process is not None and process.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"http://localhost:{int(port)}/_stcore/health", timeout=3) as response:
                if response.status == 200:
                    return True
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(1)
    return False


def stop(process):
    """
    Stop a process politely, then firmly.

    Inputs:
        process (subprocess.Popen | None): The process.

    Returns:
        None.
    """
    if process is None or process.poll() is not None:
        return
    try:
        process.terminate()
        process.wait(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        try:
            process.kill()
        except OSError:
            pass


def _include(path, root):
    """
    Whether a file belongs in the shared zip (no secrets, personal files or local data).

    Inputs:
        path (Path): The file.
        root (Path): The project folder.

    Returns:
        bool: True to include it.
    """
    relative = path.relative_to(root)
    if any(part in ZIP_EXCLUDE_DIRS for part in relative.parts[:-1]):
        return False
    if len(relative.parts) > 1 and relative.parts[0] in ZIP_EXCLUDE_TOP_DIRS:
        return False
    if path.name in ZIP_EXCLUDE_FILES or path.suffix.lower() in ZIP_EXCLUDE_SUFFIXES:
        return False
    return not (path.name.startswith(".env") and path.name != ".env.example")


def package_project(target=None, root=PROJECT_ROOT):
    """
    Make a clean zip of the project to upload to Colab / Databricks or to send to someone.

    Left out: .env and .streamlit/secrets.toml (keys and passwords), the database and data/ folder,
    Input_Files (personal documents), Archive, virtual environments, caches and logs.

    Inputs:
        target (str | Path | None): The zip to write (default: assistant5_project.zip next to the project).
        root (Path):                The project folder.

    Returns:
        dict: {"path": str, "files": int, "bytes": int}

    Raises:
        ShareError: If the zip cannot be written.
    """
    root = Path(root)
    target = Path(target) if target else root.parent / "assistant5_project.zip"
    count = 0
    try:
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(root.rglob("*")):
                if path.is_file() and path.resolve() != target.resolve() and _include(path, root):
                    archive.write(path, Path("assistant5") / path.relative_to(root))
                    count += 1
            archive.writestr("assistant5/Input_Files/READ_ME_FIRST.txt",
                             "Put the files you want the terminal assistant to read in this folder.\n")
    except OSError as error:
        raise ShareError(f"The zip could not be written: {error}") from None
    return {"path": str(target), "files": count, "bytes": target.stat().st_size}


def parse_arguments(argv=None):
    """
    Read the command-line options.

    Inputs:
        argv (list[str] | None): The options; None = the real command line.

    Returns:
        argparse.Namespace: .port, .no_app, .download, .zip
    """
    parser = argparse.ArgumentParser(description="Share the विद्यावर्धिनी सखा web app (Assistant 5) through a public link.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="local port of the app (default 8501)")
    parser.add_argument("--no-app", action="store_true", help="only open a link to an app that is already running")
    parser.add_argument("--download", action="store_true", help="download cloudflared if it is not installed")
    parser.add_argument("--zip", action="store_true", help="make a clean zip of the project and stop")
    return parser.parse_args(argv)


def main(argv=None):
    """
    Share the app: start the tunnel, start the app with its public address, print the link, wait for Ctrl+C.

    Inputs:
        argv (list[str] | None): Command-line options (see parse_arguments).

    Returns:
        int: 0 when it ended normally, 1 on a problem.
    """
    options = parse_arguments(argv)
    if options.zip:
        try:
            result = package_project()
        except ShareError as error:
            print(f"Error: {error}")
            return 1
        print(f"Made {result['path']} ({result['files']} files, {result['bytes'] / 1e6:.1f} MB). "
              "No .env, secrets, database or Input_Files inside.")
        return 0
    tunnel = app = None
    try:
        if not find_cloudflared():
            if not options.download:
                raise ShareError(f"cloudflared is not installed. {INSTALL_HINT}")
            download_cloudflared()
        port = options.port
        if options.no_app:
            if port_is_free(port):
                raise ShareError(f"No app is running on port {port}. Start it first (streamlit run app.py), "
                                 "or run share_app.py without --no-app.")
        else:
            port = free_port(options.port)
            if port != options.port:
                print(f"Port {options.port} is already in use (another app or share window?) - using port {port}.")
        print("Opening a public link (Cloudflare quick tunnel) ...")
        tunnel, url = start_tunnel(port)
        if not options.no_app:
            print("Starting the app ...")
            app = start_app(port, url)
            if not wait_until_ready(port, process=app):
                raise ShareError("The app did not start - run 'streamlit run app.py' to see why.")
        print("\n" + "=" * 70)
        print(f"  Your app is live at:  {url}")
        print("  Send this link to people. They sign in with their own account.")
        print("  It works while this window stays open. Press Ctrl+C to stop sharing.")
        print("=" * 70 + "\n")
        while (app is None or app.poll() is None) and tunnel.poll() is None:
            time.sleep(1)
        print("The app or the tunnel stopped.")
        return 1
    except ShareError as error:
        print(f"Error: {error}")
        return 1
    except KeyboardInterrupt:
        print("\nStopping - the link no longer works.")
        return 0
    finally:
        stop(app)
        stop(tunnel)


if __name__ == "__main__":
    sys.exit(main())
