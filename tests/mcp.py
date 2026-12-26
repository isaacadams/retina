"""Check the line protocol interactively and exercise an optional live tab."""
import json
import os
from pathlib import Path
import select
import subprocess

exe = Path(__file__).resolve().parents[1] / "retina"
p = subprocess.Popen([exe, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     text=True, encoding="utf-8")


def call(method, params=None, ident="1"):
    msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if ident is not None:
        msg["id"] = ident
    p.stdin.write(json.dumps(msg) + "\n")
    p.stdin.flush()
    if ident is None:
        return
    assert select.select([p.stdout], [], [], 25)[0]
    reply = json.loads(p.stdout.readline())
    assert reply["jsonrpc"] == "2.0" and reply["id"] == ident, reply
    return reply


try:
    assert call("tools/list")["error"]["code"] == -32600
    init = call("initialize", {"protocolVersion": "2025-06-18"}, 0)
    assert init["result"]["protocolVersion"] == "2025-06-18"
    call("notifications/initialized", ident=None)
    assert call("ping")["result"] == {}
    tools = call("tools/list")["result"]["tools"]
    by_name = {t["name"]: t for t in tools}
    assert len(by_name) == len(tools)
    assert by_name["agent_browser_fill"]["inputSchema"]["required"] == ["selector", "text"]
    for name, arguments in [
        ("observe", {"adaptive": True, "budget": 63}),
        ("observe", {"goal": "Test"}),
        ("observe", {"adaptive": True, "constraints": True}),
        ("observe", {"adaptive": True, "enforce": True}),
        ("observe", {"since": 0}),
        ("at", {"revision": 1, "action": "eval", "selector": "@e1"}),
        ("at", {"revision": 1, "action": "click", "selector": "button"}),
        ("unknown", {}), ("fill", {"selector": "#x"}),
        ("open", {"url": "file:///tmp/a"}), ("wait_ms", {"ms": -1}),
        ("open", {"url": "https://example.org", "extraArgs": ["--headed"]}),
        ("fill", {"selector": "#a", "text": "--executable-path"}),
        ("snapshot", {"interactive": "true"}),
    ]:
        result = call("tools/call", {"name": "agent_browser_" + name, "arguments": arguments})
        assert result["error"]["code"] == -32602, result
    if os.environ.get("RETINA_SESSION"):
        title = subprocess.check_output([exe, "get", "title"], text=True).rstrip()
        reply = call("tools/call", {"name": "agent_browser_get_title"})["result"]
        assert reply["structuredContent"]["response"]["data"]["title"] == title, reply
        direct = subprocess.check_output([exe, "mcp", "call", "agent_browser_get_title", "-"],
                                         input="{}", text=True)
        assert json.loads(direct) == reply
        def invoke(name, **args):
            return call("tools/call", {"name": "agent_browser_" + name, "arguments": args})["result"]
        subprocess.check_call([exe, "eval", "document.body.innerHTML='<button>Test</button>';true"])
        view = invoke("observe", interactive=True)["structuredContent"]["response"]["data"]
        assert "[ref=e1]" in view["snapshot"]
        assert not invoke("at", revision=view["revision"], action="click", selector="@e1")["isError"]
        update = invoke("observe", interactive=True, since=view["revision"])["structuredContent"]["response"]["data"]
        assert update["revision"] != view["revision"]
        assert invoke("at", revision=view["revision"], action="click", selector="@e1")["isError"]
        adaptive = invoke("observe", interactive=True, adaptive=True, goal="Test", budget=256)["structuredContent"]["response"]["data"]
        subprocess.check_call([exe, "eval", "document.body.innerHTML='<button>800kg van</button>';true"])
        flagged = invoke("observe", interactive=True, adaptive=True, constraints=True, goal="at least 900kg")
        assert "[exclude: need >=900kg]" in flagged["structuredContent"]["response"]["data"]["context"]
        subprocess.check_call([exe, "eval", "document.body.innerHTML='<button>800kg</button><button>Unknown</button>';true"])
        guarded = invoke("observe", interactive=True, adaptive=True, enforce=True, goal="at least 900kg")["structuredContent"]["response"]["data"]
        assert guarded["context"] == "(no eligible controls)"
        for ref, override, fails in [("@e1",True,True),("@e2",False,True),("@e2",True,False),("@e2",False,True)]:
            result = invoke("at", revision=guarded["revision"], action="click", selector=ref, allowAmbiguous=override)
            assert result["isError"] == fails, result
        assert "Test" in adaptive["context"] and adaptive["selection"]["budget"] == 256
    print(f"MCP initialization, {len(tools)} schemas, validation and ping passed")
finally:
    p.stdin.close()
    p.wait(timeout=5)

# A bad or oversized line cannot poison the following JSON-RPC request.
request = json.dumps({"jsonrpc": "2.0", "method": "ping", "id": '"'})
raw = "!\n" + " " * 1048577 + "\n" + request + "\n"
lines = subprocess.check_output([exe, "mcp"], input=raw, text=True, timeout=10).splitlines()
bad, huge, valid = map(json.loads, lines)
assert bad["error"]["code"] == -32700 and huge["error"]["code"] == -32600
assert valid["id"] == '"' and valid["result"] == {}
