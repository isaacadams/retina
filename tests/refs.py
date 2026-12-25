"""Regression tests for stale actions across targets, frames and documents."""
import json
import os
from pathlib import Path
import subprocess

from browser_exit import browser_directory, closing_browser

exe = Path(__file__).resolve().parents[1] / "retina"
with browser_directory() as home:
    env = dict(os.environ, RETINA_HOME=home)
    for key in ("RETINA_PORT", "RETINA_SESSION", "RETINA_SESSION_NAME"):
        env.pop(key, None)

    def run(*args, ok=True):
        result = subprocess.run([exe, *args], env=env, text=True, capture_output=True, timeout=30)
        assert (result.returncode == 0) == ok, (args, result)
        return result.stdout.strip()

    def setup():
        run("eval", """document.body.innerHTML='<button>Save</button>';
            window.hit=0;document.querySelector('button').onclick=()=>window.hit++;true""")
        refs = json.loads(run("snapshot", "-i", "--json"))["data"]["refs"]
        assert len(refs) == 1, refs
        return "@" + next(iter(refs))

    try:
        run(*(["--args", "--no-sandbox"] if os.getenv("TEST_NO_SANDBOX") else []),
            "open", "about:blank")
        first = setup()
        run("tab", "new", "about:blank")
        second = setup()
        assert first != second
        run("click", first, ok=False)
        assert run("eval", "window.hit") == "0"
        run("click", second)
        assert run("eval", "window.hit") == "1"
        run("tab", "close")
        run("click", second, ok=False)
        run("eval", "document.body.append(document.createElement('iframe'));true")
        run("frame", "iframe")
        run("click", first, ok=False)
        run("frame", "main")
        assert run("eval", "window.hit") == "0"
        run("click", first)
        assert run("eval", "window.hit") == "1"
        run("reload")
        third = setup()
        assert third not in (first, second)
        run("click", first, ok=False)
        assert run("eval", "window.hit") == "0"
        print("Reference isolation checks passed")
    finally:
        with closing_browser(home):
            run("close")
