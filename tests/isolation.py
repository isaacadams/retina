"""Cross-origin checks. Requires a disposable Retina session, no remote URLs."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from state import exe, run


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.events[self.path] = self.headers.get("X-Scope")
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", self.server.target + "/landing")
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


@contextmanager
def fixture():
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        server.events = {}
        server.origin = f"http://127.0.0.1:{server.server_port}"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def test(a, b, path):
    run("open", a.origin)
    run("cookies", "set", "first", "included")
    run("cookies", "set", "second", "excluded", "--url", b.origin + "/")
    run("cookies", "set", "third", "excluded", "--url", "http://localhost/")
    assert "second=excluded" in run("cookies")
    run("state", "save", path)
    snapshot = json.loads(path.read_text())
    names = {cookie["name"] for cookie in snapshot["cookies"]}
    assert "first" in names and not {"second", "third"} & names, names
    safe = {"name": "new", "value": "unchanged"}
    for attrs in ({"domain": "localhost"}, {"url": b.origin}, {"sourcePort": b.server_port},
                  {"path": "/;bad"}, {"partitionKey": {}}, {"sameSite": "Invalid"}):
        path.write_text(json.dumps(dict(snapshot, cookies=[safe, dict(name="foreign", value="x", **attrs)])))
        run("state", "load", path, fail=True)
        assert "new=unchanged" not in run("cookies")
    # Quota failures are invisible to DOMStorage.setDOMStorageItem. A partial
    # load must instead report the number of writes that actually succeeded.
    rows = [{"name": str(i), "value": "x" * 1_000_000} for i in range(6)]
    path.write_text(json.dumps({"cookies": [], "origins": [{"origin": a.origin, "localStorage": rows}]}))
    result = subprocess.run([exe, "state", "load", path], capture_output=True, text=True, timeout=25)
    count = int(run("eval", "localStorage.length"))
    assert 0 < count < len(rows)
    assert result.returncode == 1 and f"{count}/{len(rows)} confirmed" in result.stderr, result
    run("storage", "local", "clear")
    run("set", "headers", '{"Host":"other"}', fail=True)
    run("set", "headers", '{"X":"a","x":"b"}', fail=True)
    run("set", "headers", '{"X-Scope":"included"}')
    run("network", "route", "**/mock", "--abort")
    run("network", "unroute")
    run("eval", "fetch('/same').then(r=>r.text())")
    assert a.events["/same"] == "included", a.events
    run("eval", f"fetch('{b.origin}/resource').then(r=>r.text())")
    assert b.events["/resource"] is None
    run("open", a.origin + "/redirect")
    assert a.events["/redirect"] == "included" and b.events["/landing"] is None
    run("set", "headers", "{}")
    run("open", a.origin + "/after")
    assert a.events["/after"] is None


if __name__ == "__main__":
    if not os.environ.get("RETINA_SESSION") or not os.environ.get("RETINA_PORT"):
        raise SystemExit("Set RETINA_PORT and RETINA_SESSION for a disposable Chromium profile")
    with fixture() as a, fixture() as b, TemporaryDirectory() as temp:
        a.target = b.origin
        test(a, b, Path(temp) / "snapshot.json")
        print("Cross-origin state and request isolation passed")
