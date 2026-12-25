"""Use an existing disposable managed tab to exercise revision-scoped selectors."""
import json
import re
import subprocess


def run(*args, reject=False):
    p = subprocess.run(["./retina", *map(str, args)], capture_output=True, text=True, timeout=15)
    assert p.returncode == int(reject), (args, p)
    return p.stdout.strip()


def observe():
    data = json.loads(run("--json", "observe", "-i"))["data"]
    labels = re.findall(r"\bref=(e[0-9]+)\b", data["snapshot"])
    assert labels == ["e1", "e2"], data
    return int(data["revision"])


run("open", "about:blank")
try:
    run("eval", """document.body.innerHTML='<label>City <input></label><button>Save</button>';
        window.clicked='none';document.body.onclick=e=>{
        if (e.target.tagName==='BUTTON') window.clicked=e.target.textContent};true""")
    run("snapshot", "-i")
    prior = observe()
    same = json.loads(run("observe", "-i", "--since", prior, "--json"))["data"]
    first = int(same["revision"])
    assert same["kind"] == "unchanged" and first != prior, same
    run("at", prior, "click", "@e2", reject=True)
    run("at", first, "fill", "@e1", "@e2")
    assert run("at", first, "get", "value", "@e1") == "@e2"
    run("at", first, "type", "--clear", "@e1", "--", "--json")
    assert run("get", "value", "input") == "--json"
    for args in [
        ("click", "@e2"), ("at", first, "click", "@e0"),
        ("at", first, "click", "@e3"), ("at", first, "click", "button"),
        ("at", first + 1, "click", "@e2"),
        ("at", first, "eval", "document.querySelector('button').click()"),
    ]:
        run(*args, reject=True)
    assert run("eval", "window.clicked") == "none"
    run("at", first, "click", "@e2")
    assert run("eval", "window.clicked") == "Save"

    # Same name, same position, different browser node. No fallback by ordinal.
    run("eval", """window.clicked='none';const b=document.querySelector('button');
        b.replaceWith(b.cloneNode(true));true""")
    run("at", first, "click", "@e2", reject=True)
    second = observe()
    assert second != first
    run("at", first, "click", "@e2", reject=True)
    run("eval", "document.querySelector('button').textContent='Cancel'")
    run("at", second, "click", "@e2", reject=True)
    third = observe()
    assert third not in (first, second)
    run("at", second, "click", "@e2", reject=True)
    run("snapshot", "-i")
    run("at", third, "click", "@e2", reject=True)
    run("click", "@e2", reject=True)
    assert run("eval", "window.clicked") == "none"

    fourth = observe()
    run("frame", "main")
    run("at", fourth, "click", "@e2", reject=True)
    fifth = observe()
    run("reload")
    run("at", fifth, "click", "@e2", reject=True)
    print("Revision aliases, literal operands, replacement, frame and navigation checks passed")
finally:
    run("open", "about:blank")
