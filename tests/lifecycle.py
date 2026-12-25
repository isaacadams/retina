"""Exercise launch and immediate profile reuse without teardown helper waits."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from browser_exit import identity

with TemporaryDirectory() as home:
    env = dict(os.environ, RETINA_HOME=home)
    flags = ["--args", "--no-sandbox"] if os.getenv("TEST_NO_SANDBOX") else []
    for key in ("RETINA_SESSION", "RETINA_PORT"):
        env.pop(key, None)

    def run(*args, ok=True):
        r = subprocess.run(["./retina", *args], capture_output=True, text=True, env=env, timeout=40)
        assert (r.returncode == 0) == ok, (args, r)
        return r.stdout.strip()

    path = Path(home, "default.json")
    run("--executable-path", "/bin/false", "open", ok=False)
    assert not path.exists()
    for i in range(3):
        run(*flags, "open")
        session = json.loads(path.read_text())
        pid = session["pid"]
        before = identity(pid)
        assert before and session["managed"]
        run("close")
        assert not path.exists() and identity(pid) != before
    print("Failed launch and three immediate close/relaunch cycles passed")
