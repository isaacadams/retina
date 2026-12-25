"""Only run against a disposable browser on a local HTTP fixture."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from state import exe, run


def test_files(root):
    os.environ["RETINA_HOME"] = str(root)
    page = urlsplit(run("get", "url"))
    assert page.hostname in ("localhost", "127.0.0.1")
    origin = f"{page.scheme}://{page.netloc}"
    run("cookies", "import", "--header", "Cookie: color=blue; sample=a==", "--origin", origin)
    assert "sample=a==" in run("cookies")
    run("cookies", "import", "--header", "oops=yes", "--origin", "https://other.invalid", fail=True)
    run("cookies", "import", "--header", "oops=yes\nsecond=row", fail=True)
    file = root / "samples.txt"
    file.write_text("plain=yes; count=2\n")
    run("cookies", "import", "--file", file)
    assert "plain=yes" in run("cookies")
    file.write_text(json.dumps([{"name": "cookie1", "value": "yes", "domain": page.hostname, "path": "/"}]))
    run("cookies", "import", "--file", file)
    assert "cookie1=yes" in run("cookies")
    file.write_text('[{"name":"oops","value":"yes"},{"name":"oops2","value":"yes","domain":"other.invalid"}]')
    run("cookies", "import", "--file", file, fail=True)
    assert "oops=yes" not in run("cookies")
    run("state", "save", "--name", "test_entry")
    assert run("state", "list") == "test_entry"
    assert "1 origins" in run("state", "show", "test_entry")
    run("state", "rename", "test_entry", "second")
    run("state", "save", "--name", "recent")
    run("state", "load", "--name", "recent")
    run("state", "rename", "second", "recent", fail=True)
    run("state", "clean", "--older-than", "0", fail=True)
    run("state", "clear", "../second", fail=True)
    run("state", "clear", fail=True)
    directory = root / "states"
    other = directory / "state-unknown.json"
    other.write_text("{}")
    other.chmod(0o600)
    link = directory / "state-alias.json"
    link.symlink_to(file)
    os.utime(directory / "state-second.json", (0, 0))
    run("state", "clean", "--older-than", "7")
    assert run("state", "list") == "recent"
    run("state", "clear", "recent")
    run("state", "save", "--name", "discard")
    run("state", "save", "--name", "other")

    def claim(name):
        return subprocess.run([exe, "state", "rename", name, "taken"],
                              capture_output=True, timeout=10).returncode

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(claim, ["discard", "other"])) == [0, 1]
    assert len(run("state", "list").splitlines()) == 2
    run("state", "clear", "--all")
    assert not run("state", "list")
    assert link.is_symlink() and file.is_file() and other.read_text() == "{}"
    print("Managed state and origin-bound cookie imports passed")


if __name__ == "__main__":
    if not os.environ.get("RETINA_SESSION") or not os.environ.get("RETINA_PORT"):
        raise SystemExit("Set RETINA_PORT and RETINA_SESSION for a disposable local test page")
    with TemporaryDirectory() as temp:
        test_files(Path(temp))
