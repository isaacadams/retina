"""Run against an open disposable Retina tab. No external network is used."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
import subprocess
import time

started, release = Event(), Event()


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/slow":
            started.set()
            release.wait(10)
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<body>Ready</body>")

    def log_message(self, *args):
        pass


def run(*args, failure=None):
    p = subprocess.run(["./retina", *args], capture_output=True, text=True, timeout=5)
    if failure:
        assert p.returncode and failure in p.stderr, (args, p)
    else:
        assert not p.returncode, (args, p)
    return p.stdout.strip()


with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        run("open", f"http://127.0.0.1:{server.server_port}/")
        for js in ("new Promise(r=>setTimeout(()=>r(true),300))", "new Promise(()=>{})"):
            before = time.monotonic()
            run("wait", "--fn", js, "--timeout", "50", failure="timed out")
            assert time.monotonic() - before < 1.5
            assert run("eval", "40+2") == "42"
        run("wait", "--fn", "Promise.reject('bad')", failure="evaluation failed")
        run("wait", "--fn", "Promise.resolve(true)", "--timeout", "1000")
        run("wait", "--load", "networkidle", "--timeout", "3000")
        run("eval", "void fetch('/slow')")
        assert started.wait(2)
        run("wait", "--load", "networkidle", "--timeout", "650", failure="timed out")
        before = time.monotonic()
        release.set()
        run("wait", "--load", "networkidle", "--timeout", "3000")
        assert time.monotonic() - before >= .49
    finally:
        release.set()
        server.shutdown()
        run("open", "about:blank")
print("Wait deadline and pending network checks passed")
