"""Verify the recorded browser/model trace without running the model."""
import json
from pathlib import Path
import sys

from enforcement import ARMS, CASES, REF, prompt_for


def report(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
    assert len(rows) == len(ARMS)*len(CASES)
    models = set()
    for arm in ARMS:
        group = [r for r in rows if r["tool"] == arm]
        assert [r["task"] for r in group] == list(range(len(CASES)))
        correct = supported = unsupported = reviewed = blocked = withheld = 0
        strict = 0
        for row in group:
            name, goals, stages, key = CASES[row["task"]]
            assert not row["dry"] and name == row["name"]
            assert row["expected"] == "/".join(map(str,key))
            assert row["success"] == (row["error"] is None and row["result"] == row["expected"])
            assert len(row["turns"]) == 5 and row["error"] is None
            choices = []
            for i, turn in enumerate(row["turns"]):
                models.add((turn["model"],turn["server"]))
                assert turn["input"]+turn["output"] == turn["total"]
                prefix, suffix = prompt_for(goals[i],i,"@@PAGE@@").split("@@PAGE@@")
                assert turn["prompt"].startswith(prefix) and turn["prompt"].endswith(suffix)
                page = turn["prompt"][len(prefix):-len(suffix)]
                refs = REF.findall(page)
                answer = turn["answer"].removeprefix("@")
                assert answer in refs and len(refs) == len(set(refs))
                positions = {}
                for j, label in enumerate(stages[i]):
                    lines = [line for line in page.splitlines() if f'"{label}"' in line]
                    if not lines:
                        assert arm == "enforce" and j != key[i]
                        continue
                    assert len(lines) == 1
                    positions[REF.search(lines[0])[1]] = str(j)
                choices.append(positions.get(answer,"other"))
                correct += choices[-1] == str(key[i])
                meta = turn["observation"]
                if arm == "enforce":
                    if meta.get("unsupported"):
                        assert "--enforce" not in meta["command"]
                        unsupported += 1
                        continue
                    supported += 1
                    assert "--enforce" in meta["command"]
                    conflicts = set(meta["enforcement"]["blocked"])
                    review = set(meta["enforcement"]["review"])
                    assert not conflicts.intersection(review) and not conflicts.intersection(refs)
                    # Main precedes the navigation landmark on every fixture.
                    task_refs = {"e1","e2","e3","e4"}
                    blocked += len(task_refs & conflicts)
                    withheld += len(task_refs & review)
                    if meta.get("reviewed"):
                        assert set(refs) <= review and task_refs <= review
                        reviewed += 1
                    else:
                        assert not review.intersection(refs)
                        assert set(positions) == task_refs - conflicts - review
            assert row["result"] == "/".join(choices)
            strict += row["success"] and not any(t["observation"].get("reviewed") for t in row["turns"])
            for k in ("input","output","total"):
                assert row[k] == sum(t[k] for t in row["turns"])
            assert row["tool_seconds"] == sum(c["seconds"] for c in row["calls"])
            assert row["inference_seconds"] == sum(t["seconds"] for t in row["turns"])
            assert row["tool_seconds"]+row["inference_seconds"] <= row["seconds"]
        stats = {k:sum(r[k] for r in group) for k in ("success","input","output","total","seconds","tool_seconds")}
        cost = stats["seconds"]*.20/3600
        stats.update(correct=correct,success_without_review=strict,guarded_steps=supported,
                     unsupported=unsupported,reviewed=reviewed,blocked_options=blocked,
                     ambiguous_options=withheld,estimated_usd=cost,
                     per_success=cost/stats["success"] if stats["success"] else None)
        print(arm,json.dumps(stats))
    assert len(models)==1


if __name__ == "__main__":
    report(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name("enforcement.jsonl"))
