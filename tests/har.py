"""Capture localhost requests in a disposable managed browser."""
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread

exe = Path(__file__).resolve().parents[1] / "retina"


def run(*args, fail=False):
    result = subprocess.run([exe, *args], capture_output=True, text=True, timeout=25)
    assert result.returncode == int(fail), (args, result.stdout, result.stderr)
    return result.stdout.rstrip()


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path.startswith("/redirect"):
            self.send_response(302)
            self.send_header("Location", "/page?q=secret-value")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Set-Cookie", "auth=secret-cookie")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b"<title>HAR test</title>Fixture response")


with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server, TemporaryDirectory() as d:
    Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    run("network", "har", "stop", Path(d) / "absent.har", fail=True)
    for mode in ("default", "text", "all"):
        flags = [] if mode == "default" else ["--content", mode]
        run("network", "har", "start", *flags)
        run("network", "har", "start", fail=True)
        run("open", origin + "/redirect")
        run("eval", """fetch('/api?q=secret-id', {
            headers: {Authorization:'Bearer secret-token'}
        }).then(r=>r.text())""")
        path = Path(d) / f"{mode}.har"
        run("network", "har", "stop", Path(d) / "missing" / "error.har", fail=True)
        run("network", "har", "stop", path)
        assert path.stat().st_mode & 0o077 == 0
        text = path.read_text()
        assert "secret-" not in text
        log = json.loads(text)["log"]
        assert log["version"] == "1.2"
        entries = {e["request"]["url"]: e for e in log["entries"]}
        assert entries[origin + "/redirect"]["response"]["redirectURL"] == origin + "/page"
        api = entries[origin + "/api"]
        assert api["response"]["status"] == 200
        assert api["time"] >= 0 and datetime.fromisoformat(api["startedDateTime"].replace("Z", "+00:00")).year >= 2020
        assert ("Fixture response" in text) == (mode != "default")
        run("network", "har", "stop", Path(d) / "after.har", fail=True)
    server.shutdown()
print("HAR capture, redaction, retry and content checks passed")
