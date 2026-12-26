"""Exercise guarded aliases on a disposable page, including rejected side effects."""
from adaptive import reject
from observation import observe, run


def observe_guarded(goal="Choose a van that carries 900kg", since=None):
    return observe("-i", "--adaptive", "--goal", goal, "--enforce", since=since)


def clicks():
    return run("eval", "window.hits.join(',') || 'none'").strip()


def test():
    run("eval", """document.body.innerHTML = `
       <button id="small">800kg van</button>
       <button id="unknown">Van capacity pending</button>
       <button id="large">950kg van</button>
       <label>950kg reference <input></label>`;
       window.hits=[];document.body.onclick=e=>{
         if(e.target.tagName==='BUTTON') window.hits.push(e.target.id)
       };true""")
    reject("observe", "--adaptive", "--enforce")
    reject("observe", "--enforce", "--goal", "at least 900kg")
    first = observe_guarded()
    assert first["enforcement"] == {"blocked":["e1"], "review":["e2"]}, first
    assert "[ref=e1]" not in first["context"] and "[ref=e2]" not in first["context"]
    assert "[ref=e3]" in first["context"] and "[ref=e4]" in first["context"]
    reject("observe", "--adaptive", "--goal", "buy a van", "--enforce")
    rev = str(first["revision"])
    for slot, label in enumerate(["800kg van", "Van capacity pending", "950kg van"], 1):
        assert f'button "{label}" [ref=e{slot}]' in first["snapshot"], first

    # The guard must hold even if a caller skips the short-ref CLI translation.
    for slot in (1, 2):
        short = f"@e{slot}"
        packed = 10**12 + int(rev)*10**6 + slot  # aliases.blood
        reject("click", short)
        reject("click", f"@e{packed}")
        reject("at", rev, "click", short)
        reject("at", rev, "click", short[1:])
    reject("at", rev, "--allow-ambiguous", "click", "@e1")
    reject("at", rev, "--allow-ambiguous", "click", "@e99")
    reject("at", rev, "drag", "@e3", "@e1")
    reject("at", rev, "--allow-ambiguous", "drag", "@e2", "@e1")
    reject("at", rev, "--allow-ambiguous", "click", "@e3")
    assert clicks() == "none"

    # A literal that looks like a blocked ref must stay ordinary input.
    run("at", rev, "fill", "@e4", "@e1")
    assert run("get", "value", "input").strip() == "@e1"
    run("at", rev, "click", "@e3")
    assert clicks() == "large"
    run("at", rev, "--allow-ambiguous", "click", "@e2")
    assert clicks() == "large,unknown"
    reject("at", rev, "click", "@e2")
    reject("at", rev, "--allow-ambiguous", "click", "@e1")
    assert clicks() == "large,unknown"

    # Re-evaluate even when the canonical accessibility text hasn't changed.
    before = observe_guarded()
    after = observe_guarded("Choose a van under 900kg", since=before["revision"])
    assert after["kind"] == "unchanged" and after["revision"] != before["revision"], after
    reject("at", before["revision"], "--allow-ambiguous", "click", "@e2")
    reject("at", after["revision"], "click", "@e3")
    assert clicks() == "large,unknown"
    current = str(after["revision"])
    run("at", current, "click", "@e1")
    assert clicks() == "large,unknown,small"

    # An override cannot rescue a binding with a changed name.
    run("eval", "document.getElementById('unknown').textContent='1200kg van';true")
    reject("at", current, "--allow-ambiguous", "click", "@e2")
    assert clicks() == "large,unknown,small"

    # Advisory mode on a new revision must still permit conflicting choices.
    hints = observe("-i", "--adaptive", "--goal", "at least 900kg", "--constraints")
    assert "[exclude:" in hints["context"], hints
    run("at", str(hints["revision"]), "click", "@e1")
    assert clicks() == "large,unknown,small,small"
    print("Guarded refs, per-call ambiguity override, goal changes and advisory mode passed")


if __name__ == "__main__":
    run("open", "about:blank")
    try:
        test()
    finally:
        run("open", "about:blank")
