"""Run in a dedicated managed browser before exercising other suites."""
import concurrent.futures
import json
import os
from pathlib import Path
import socket
import struct
import signal
import subprocess

root = Path(os.environ["RETINA_HOME"])
session = json.loads((root / "default.json").read_text())
sock = root / f'{session["port"]}-{session["id"]}.sock'


def call(*args, fail=False):
    p = subprocess.run(["./retina", *args], text=True, capture_output=True, timeout=25)
    assert p.returncode == int(fail), (args, p.stdout, p.stderr)
    return p.stdout.strip()


def request(payload):
    with socket.socket(socket.AF_UNIX) as conn:
        conn.settimeout(5)
        conn.connect(str(sock))
        conn.sendall((json.dumps(payload) + "\n").encode())
        return json.loads(conn.makefile("rb").readline())


arg = {"expression": 'JSON.stringify({error: "Page.javascriptDialogOpening"})', "returnByValue": True}
reply = request({"params": arg, "method": "Runtime.evaluate", "id": 1})
assert json.loads(reply["result"]["result"]["value"]) == {"error": "Page.javascriptDialogOpening"}
call("eval", "document.title='original'")
for cmd in [("session", "typo"), ("tab", "list", "typo"), ("open", "about:blank", "--wait-until", "typo")]:
    call(*cmd, fail=True)
assert call("get", "title") == "original"
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    results = list(pool.map(lambda n: request({"id":1, "method":"Runtime.evaluate",
                                               "params":{"expression": str(n)}}), range(12)))
assert [r["result"]["result"]["value"] for r in results] == list(range(12))
info = sock.with_suffix(".stream")
info.write_text("http://127.0.0.1:0/expired")
assert call("stream", "status") == "disabled"
# Only the disposable daemon created for this test owns this target.
# An unclean exit must leave the browser usable and old refs retired.

call("eval", "document.body.innerHTML='<button>Save</button>';true")
old = next(iter(json.loads(call("--json", "snapshot", "-i"))["data"]["refs"]))
with socket.socket(socket.AF_UNIX) as client:
    client.connect(str(sock))
    pid, uid, _ = struct.unpack("3i", client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    assert uid == os.getuid() and pid > 1
    assert Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")[1:4] == [
        b"__serve", str(session["port"]).encode(), session["id"].encode()]
    os.kill(pid, signal.SIGKILL)
    client.settimeout(3)
    try:
        assert not client.recv(1)
    except ConnectionResetError:
        pass  # abrupt exit may reset the connection instead of a clean EOF
assert call("get", "title") == "original"
fresh = next(iter(json.loads(call("--json", "snapshot", "-i"))["data"]["refs"]))
assert fresh != old
call("click", "@"+old, fail=True)
print("CDP fields, concurrent clients, terminal escaping, argument validation and stale viewer passed")
