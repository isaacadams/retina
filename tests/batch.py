"""Run with the same disposable browser and page as state.py."""
from state import run, exe
import json
import subprocess

results = json.loads(run("batch", "--json", "storage session set key 'two words'", "storage session key"))
assert len(results) == 2 and results[1]["result"] == {"key": "key", "value": "two words"}
assert json.loads(run("storage", "session", "--json"))["data"]["data"]["key"] == "two words"
assert "cookies" in json.loads(run("--json", "cookies"))["data"]
failed = json.loads(run("batch", "--json", "--bail", "--omit-command", "storage invalid", "cookies", fail=True))
assert len(failed) == 1 and failed[0]["index"] == 0 and not failed[0]["success"] and "command" not in failed[0]
run("batch", "batch cookies", fail=True)
run("batch", "storage session set key 'unterminated", fail=True)
literal = "$(echo hello); *"
commands = [["storage", "session", "set", "key", literal], ["storage", "session", "key"]]
p = subprocess.run([exe, "--json", "batch"], text=True, capture_output=True, input=json.dumps(commands), timeout=25, check=True)
assert json.loads(p.stdout)[1]["result"]["value"] == literal
print("Batch argv, stdin, quoting, bail and JSON checks passed")

for script, result in [("40+2", 42), ("const name='東京';\nname+'!'", "東京!")]:
    proc = subprocess.run([exe,"--json","eval","--stdin"], input=script, text=True,
                          capture_output=True, check=True, timeout=15)
    assert json.loads(proc.stdout)["data"]["result"] == result
run("--json", "batch", "eval --stdin", fail=True)
