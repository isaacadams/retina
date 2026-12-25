"""Compare every incremental observation with a separate uncached AX read."""
import json
from pathlib import Path
import subprocess

exe = Path(__file__).resolve().parents[1] / "retina"


def run(*args):
    p = subprocess.run([exe, *args], text=True, capture_output=True, timeout=20)
    assert p.returncode == 0, (args, p.stdout, p.stderr)
    return p.stdout


def observe(*options, since=None):
    base = [] if since is None else ["--since", str(since)]
    response = json.loads(run("observe", "--json", *options, *base))
    assert response["success"], response
    data = response["data"]
    assert data["revision"] > 0 and data["cached"], data
    if since is None:
        assert data["kind"] == "full" and data["reused"] == 0, data
    return data


def replay(before, update):
    if update["kind"] == "full":
        assert not update["base"] and not update["patch"], update
        return update["snapshot"]
    assert update["base"] == before["revision"], update
    if update["kind"] == "unchanged":
        assert not update["snapshot"] and not update["patch"], update
        return before["snapshot"]
    assert update["kind"] == "delta" and update["patch"], update
    lines = before["snapshot"].split("\n")
    human = []
    for edit in update["patch"]:
        start = edit["start"]
        stop = start + edit["delete"]
        assert 0 <= start <= stop <= len(lines), edit
        human.extend("- " + row for row in lines[start:stop])
        human.extend("+ " + row for row in edit["insert"])
        lines[start:stop] = edit["insert"]
    assert update["snapshot"] == "\n".join(human), update
    return "\n".join(lines)


def test():
    run("eval", """document.body.innerHTML = `
      <span id="label">City</span>
      <section id="panel">
        <input id="city" aria-labelledby="label">
        <input type=checkbox id="ok" aria-label="Confirm">
        <button id="more" aria-expanded="false">Options</button>
        <span>Echo</span><span>Echo</span>
        <button id="save">Save</button>
        <button>Cancel</button><button>Cancel</button>
        <a id="help" href="https://example.invalid/a">Help</a>
      </section><button>Outside</button>`;true""")
    scoped = ("-i", "-u", "-s", "#panel")
    prior = observe(*scoped)
    assert "City" in prior["snapshot"] and "Outside" not in prior["snapshot"]
    assert prior["snapshot"].count('"Cancel"') == 2
    unchanged = observe(*scoped, since=prior["revision"])
    assert unchanged["kind"] == "unchanged" and unchanged["reused"] > 0, unchanged
    assert replay(prior, unchanged) == prior["snapshot"]
    prior = observe(*scoped)
    # Keep the same HTML nodes for property-only and computed name changes.
    # The name source is deliberately outside the selected region.
    changes = [
        ("city.value='東京'", "東京"),
        ("city.focus()", "focused"),
        ("ok.checked=true", "checked=true"),
        ("more.setAttribute('aria-expanded','true')", "expanded=true"),
        ("label.textContent='Destination'", "Destination"),
        ("save.disabled=true", "disabled"),
        ("help.href='https://example.invalid/b'", "example.invalid/b"),
        ("panel.insertAdjacentHTML('beforeend','<button>Cancel</button>')", "Cancel"),
        ("panel.lastElementChild.remove()", "Help"),
        ("panel.prepend(help)", "Help"),
        ("more.hidden=true", "Confirm"),
        ("more.hidden=false;save.disabled=false;ok.checked=false", "checked=false"),
    ]
    deltas = 0
    for expr, expected in changes:
        run("eval", "(()=>{const [city,ok,more,label,save,help,panel] = "
            "['city','ok','more','label','save','help','panel'].map(id=>document.getElementById(id));"
            + expr + ";return true})()")
        incremental = observe(*scoped, since=prior["revision"])
        reconstructed = replay(prior, incremental)
        oracle = observe(*scoped)
        assert reconstructed == oracle["snapshot"], (expr, prior, incremental, oracle)
        assert expected in reconstructed and reconstructed != prior["snapshot"], (expr, reconstructed)
        deltas += incremental["kind"] == "delta"
        prior = oracle
    assert deltas > 0

    # New scope, stale revision, changed options and navigation require fresh data.
    whole = observe("-i", since=prior["revision"])
    assert whole["kind"] == "full" and "Outside" in whole["snapshot"]
    stale = observe("-i", since=prior["revision"])
    assert stale["kind"] == "full"
    text = observe(since=stale["revision"])
    assert text["kind"] == "full" and text["snapshot"].count('"Echo"') >= 2
    run("eval", "document.querySelector('span + span').textContent='Final';true")
    changed = observe(since=text["revision"])
    assert replay(text, changed) == observe()["snapshot"]
    before = observe()
    run("open", "about:blank")
    reset = observe(since=before["revision"])
    assert reset["kind"] == "full" and "Destination" not in reset["snapshot"]
    print("Observation replay, AX mutations, cache invalidation and fresh reads passed")


if __name__ == "__main__":
    run("open", "about:blank")
    try:
        test()
    finally:
        run("open", "about:blank")
