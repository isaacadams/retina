"""Test a disposable, isolated Chromium profile on a local HTTP page."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

exe = Path(__file__).resolve().parents[1] / "retina"


def run(*args, fail=False):
    p = subprocess.run([exe, *args], capture_output=True, text=True, timeout=25)
    assert p.returncode == int(fail), (args, p.stdout, p.stderr)
    return p.stdout.rstrip()


def test():
    for kind in ("local", "session"):
        value = kind + ' "café"'
        run("storage", kind, "set", "key", value)
        assert run("storage", kind, "key") == f"key: {value}"
        assert run("storage", kind, "get", "key") == f"key: {value}"
        run("storage", kind, "clear", "invalid", fail=True)
    run("cookies", "set", "hello", "state", "--http-only", "--same-site", "Lax")
    run("cookies", "set", "x", "y", "--bogus", fail=True)
    with TemporaryDirectory() as d:
        file = Path(d) / "state.json"
        run("state", "save", file)
        assert not (file.stat().st_mode & 0o077)
        assert "1 origins" in run("state", "show", file)
        for kind in ("local", "session"):
            run("storage", kind, "clear")
            assert run("storage", kind, "key") == "key: null"
        run("cookies", "clear")
        assert "hello=state" not in run("cookies")
        run("state", "load", file)
        assert "hello=state" in run("cookies")
        for kind in ("local", "session"):
            assert run("storage", kind, "key") == f'key: {kind} "café"'
        file.write_text('{"origins":[{"origin":"https://elsewhere.invalid"}],"cookies":[]}')
        run("state", "load", file, fail=True)
    run("set", "viewport", "640", "480", "2")
    assert "640" in run("eval", "innerWidth")
    run("set", "viewport", "640", "480", "NaN", fail=True)
    run("set", "geo", "100", "12", fail=True)
    run("set", "headers", '{"X":1}', fail=True)
    run("set", "media", "dark", "reduced-motion")
    assert "true" in run("eval", "matchMedia('(prefers-color-scheme: dark)').matches")
    run("network", "route", "**/status", "--body", '{"mock":true}')
    assert "mock" in run("eval", "fetch('/status').then(r=>r.text())")
    run("network", "unroute")
    print("Storage, cookies, state, viewport, media and network route checks passed")


if __name__ == "__main__":
    if not os.environ.get("RETINA_SESSION") or not os.environ.get("RETINA_PORT"):
        raise SystemExit("Set RETINA_PORT and RETINA_SESSION for a disposable Chromium profile on a local page")
    test()
