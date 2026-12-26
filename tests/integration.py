"""Run the CLI tests in a disposable Chromium profile on Linux."""
from pathlib import Path
from browser_exit import browser_directory, closing_browser
import os, subprocess, sys, time

root = Path(__file__).resolve().parents[1]
os.chdir(root)
chrome = os.getenv("RETINA_EXECUTABLE_PATH", "chromium")
opts = ["--no-sandbox"] if os.getenv("TEST_NO_SANDBOX") else []
with browser_directory() as temp:
    session = Path(temp) / "retina"
    profile = Path(temp) / "profile"
    env = dict(os.environ, RETINA_HOME=str(session))
    for key in ("RETINA_PORT", "RETINA_SESSION", "RETINA_SESSION_NAME"):
        env.pop(key, None)
    def run(*args):
        subprocess.run(args, env=env, check=True, timeout=120)
    run(sys.executable, "tests/lifecycle.py")
    run(sys.executable, "tests/navigation.py")
    run(sys.executable, "tests/refs.py")
    try:
        run("./retina", *(["--args", "--no-sandbox"] if opts else []), "open", "about:blank")
        run(sys.executable, "tests/protocol.py")
        run(sys.executable, "tests/observation.py")
        run(sys.executable, "tests/adaptive.py")
        run(sys.executable, "tests/enforcement.py")
        run(sys.executable, "tests/aliases.py")
        run("bash", "tests/actions.frame.sh")
        run(sys.executable, "tests/actions.wait.py")
        run("bash", "tests/record.sh")
        run(sys.executable, "tests/har.py")
        run(sys.executable, "tests/stream.py")
    finally:
        with closing_browser(session):
            run("./retina", "close")
    browser = subprocess.Popen([chrome, "--headless", "--remote-debugging-port=0",
        "--user-data-dir=" + str(profile), *opts, "about:blank"], stderr=subprocess.DEVNULL)
    try:
        f = profile / "DevToolsActivePort"
        for _ in range(200):
            if f.exists() and f.stat().st_size: break
            time.sleep(.05)
        env["RETINA_PORT"] = f.read_text().splitlines()[0]
        env["RETINA_SESSION"] = subprocess.check_output(["./retina", "start"], env=env, text=True).strip()
        for script in ("smoke", "actions", "capture"):
            run("bash", "tests/" + script + ".sh")
        for script in ("state", "isolation", "batch", "mcp", "state_files"):
            run(sys.executable, "tests/" + script + ".py")
        run("./retina", "close")
    finally:
        if browser.poll() is None: browser.terminate()
        browser.wait(timeout=20)
