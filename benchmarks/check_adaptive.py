"""Audit the recorded model inputs and page results offline. No inference required."""
import json
import re
from pathlib import Path
from adaptive import ARMS, CASES, LEGACY, REF, report, step_goal

HERE = Path(__file__).resolve().parent
models = set()
for name, arms, cases in [
    ("adaptive", ARMS, CASES),
    ("adaptive-legacy", ["adaptive"], LEGACY),
    ("adaptive-split", ["adaptive", "upstream-delta", "upstream-main"], CASES),
    ("constraints", ["constraints","adaptive","upstream-delta","upstream-main"], CASES),
    ("adaptive-main", ["upstream-main"], CASES),
]:
    path = HERE / (name + ".jsonl")
    report(path)
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert {r["tool"] for r in rows} == set(arms)
    for r in rows:
        task, goal, stages, _ = cases[r["task"]]
        assert r["legacy"] == (cases is LEGACY)
        assert task == r["name"]
        assert len(r["turns"]) == len(stages) and r["error"] is None
        choices = []
        for i, (t, labels) in enumerate(zip(r["turns"], stages)):
            models.add((t["model"], t["server"]))
            assert r.get("split", False) == (name in ("adaptive-split", "constraints"))
            hint = step_goal(goal, i, len(stages)) if r.get("split") else goal
            prefix = f"Goal: {hint}\nStep {i+1} of {len(stages)}. Pick one button for this step.\n"
            suffix = "\nReply only with @ followed by the displayed ref (e and digits)."
            assert t["prompt"].startswith(prefix) and t["prompt"].endswith(suffix)
            text = t["prompt"][len(prefix):-len(suffix)]
            refs = REF.findall(text)
            assert len(set(refs)) == len(refs)
            displayed = []
            for label in labels:
                lines = [line for line in text.splitlines() if f'"{label}"' in line]
                assert len(lines) == 1, (name, task, i, label)
                displayed.append(REF.search(lines[0])[1])
            answer = t["answer"].removeprefix("@")
            assert answer in refs
            choices.append(str(displayed.index(answer)) if answer in displayed else "other")
            if r["tool"] in ("adaptive", "constraints"):
                sel = t["observation"]["selection"]
                assert sel["characters"] == len(text) and sel["kept"] == len(text.splitlines())
                assert sel["budget"] == 1200
        assert "/".join(choices) == r["result"]
    if name == "constraints":
        # Same model inputs as 0.5 except for explicit evidence on controls.
        by_key = {(r["tool"],r["task"]):r for r in rows}
        changes = 0
        for idx in range(len(cases)):
            plain = by_key["adaptive",idx]
            notes = by_key["constraints",idx]
            for before, after in zip(plain["turns"],notes["turns"]):
                assert "--constraints" in after["observation"]["command"]
                assert "--constraints" not in before["observation"]["command"]
                clean = re.sub(r" \[exclude: [^\]\n]+\]", "", after["prompt"])
                assert clean == before["prompt"]
                changes += clean != after["prompt"]
        assert changes > 0
assert len(models) == 1
