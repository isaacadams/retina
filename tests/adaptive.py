"""Model-facing projections must preserve the canonical observation and bindings."""
import json
import re
import subprocess

from observation import exe, replay, run

GOAL = 'Send a receipt to 東京 with the note "@e1". Keep the archive checkbox selected.'


def view(goal, previous=None, budget=1200):
    args = ["observe", "-i", "--adaptive", "--goal", goal, "--budget", str(budget), "--json"]
    if previous:
        args.extend(["--since", str(previous["revision"])])
    data = json.loads(run(*args))["data"]
    selection = data["selection"]
    assert data["context"] and selection["budget"] == budget, data
    assert selection["characters"] == len(data["context"]), data
    assert selection["kept"] == len(data["context"].splitlines()), data
    assert (selection["mode"] == "expanded") == (len(data["context"]) > budget), data
    if previous:
        assert data["revision"] != previous["revision"]
        # Keep the full canonical text in our client even for a filtered observation.
        data["snapshot"] = replay(previous, data)
    else:
        assert data["kind"] == "full"
    # The selector may discard entire rows, but cannot invent or renumber a control.
    canonical = data["snapshot"].splitlines()
    assert selection["kept"] + selection["omitted"] == len(canonical), data
    for row in data["context"].splitlines():
        assert row in canonical, (row, data)
    return data


def ref(data, label):
    row, = [line for line in data["context"].splitlines() if f'"{label}"' in line]
    return "@" + re.search(r"\bref=(e[0-9]+)\]", row)[1]


def reject(*args):
    result = subprocess.run([exe, "--json", *map(str, args)], text=True, capture_output=True, timeout=20)
    assert result.returncode == 1 and json.loads(result.stdout)["success"] is False, result


def test():
    # Put navigation first, so the first visible task control cannot be @e1.
    run("eval", """document.body.innerHTML = `
        <nav><button>Aurora calendar</button><button>Resources</button>
        <button>Bookmarks</button><button>Directory</button>
        <button>Dashboard</button><button>Guides</button></nav>
        <main><label>Note <input value="東京 @e1"></label>
        <label><input type="checkbox" checked>Archive</label>
        <button id="send">Send receipt</button><button id="draft">Save draft</button></main>`;
        window.lastHit='untouched';document.body.addEventListener('click',e=>window.lastHit=e.target.id);true""")
    initial = view(GOAL)
    assert "Aurora calendar" in initial["snapshot"] and "Aurora calendar" not in initial["context"], initial
    assert "東京 @e1" in initial["context"], initial
    send = ref(initial, "Send receipt")
    assert send != "@e1" and 'checkbox "Archive" [checked=true' in initial["context"], initial

    # A changing alternative should not hide the still-valid, unchanged action.
    run("eval", "document.querySelector('#draft').textContent='Save a copy';true")
    update = view(GOAL, initial)
    assert update["kind"] == "delta" and "Save a copy" in update["context"], update
    assert ref(update, "Send receipt") == send and 'checkbox "Archive" [checked=true' in update["context"], update

    # Relevance changes even if not one browser node was modified.
    nav = view("Open Aurora calendar", update)
    assert nav["kind"] == "unchanged" and ref(nav, "Aurora calendar"), nav
    current = view(GOAL, nav)
    assert current["kind"] == "unchanged" and ref(current, "Send receipt") == send, current
    reject("at", update["revision"], "click", send)
    assert run("eval", "window.lastHit").strip() == "untouched"
    run("at", str(current["revision"]), "click", send)
    assert run("eval", "window.lastHit").strip() == "send"

    stale = view(GOAL, initial)
    assert stale["kind"] == "full" and "Save a copy" in stale["snapshot"], stale
    for bound in (64, 65536):
        view(GOAL, budget=bound)
    for bad in ("0", "63", "65537", "-1", "NaN"):
        reject("observe", "--adaptive", "--goal", GOAL, "--budget", bad)
    reject("observe", "--adaptive", "--budget")
    reject("observe", "--adaptive", "--goal")
    reject("observe", "--goal", GOAL)
    reject("observe", "--budget", "1000")
    reject("observe", "--adaptive", "--adaptive")
    reject("observe", "--adaptive", "--goal", "")
    reject("observe", "--adaptive", "--goal", "界" * 1400)
    reject("observe", "--adaptive", "--goal", GOAL, "--goal", GOAL)
    reject("observe", "--adaptive", "--budget", "256", "--budget", "128")

    # A warning from outside the task region should reach the model even in
    # interactive mode, where the canonical view normally drops static text.
    run("eval", """document.body.insertAdjacentHTML('beforeend',
        '<div role="alert">Seat allocation changed</div>');true""")
    args = ("observe", "-i", "--adaptive", "--goal", GOAL, "--json")
    alert = json.loads(run(*args))["data"]
    assert "Seat allocation changed" in alert["context"], alert
    run("eval", """document.querySelector('[role=alert]').textContent='Reservation cancelled';true""")
    fresh = json.loads(run(*args, "--since", str(alert["revision"])))["data"]
    assert fresh["kind"] == "unchanged", fresh
    assert "Reservation cancelled" in fresh["context"] and "Seat allocation changed" not in fresh["context"], fresh
    reject("observe", "--constraints", "--adaptive")
    reject("observe", "--constraints", "--goal", "before 9am")
    run("eval", "document.body.innerHTML='<button>8:55am</button><button>9am</button>';true")
    controls = ("observe", "-i", "--json", "--adaptive", "--goal", "before 9am")
    plain = json.loads(run(*controls))["data"]
    flagged = json.loads(run(*controls, "--constraints", "--since", str(plain["revision"])))["data"]
    assert flagged["kind"] == "unchanged" and "[exclude" not in plain["context"]
    assert flagged["context"] == plain["context"] + " [exclude: need <9am]", flagged
    assert flagged["selection"]["characters"] == len(flagged["context"])
    reset = json.loads(run(*controls, "--since", str(flagged["revision"])))["data"]
    assert reset["context"] == plain["context"] and reset["kind"] == "unchanged"
    print("Adaptive selection, unchanged alternatives, Unicode, replay, goal changes and revision checks passed")


if __name__ == "__main__":
    run("open", "about:blank")
    try:
        test()
    finally:
        run("open", "about:blank")
