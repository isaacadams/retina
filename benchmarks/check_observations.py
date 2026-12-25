"""Regrade saved trials and print comparable totals. No browsers or model required."""
from collections import Counter
from pathlib import Path
from statistics import median
import json
from paired import tasks
from workflows import ARMS, CASES, report

ROOT = Path(__file__).parent


def read(name):
    return [json.loads(s) for s in (ROOT/name).read_text().splitlines()]


def aggregate(rows):
    count = len(rows)
    completed = sum(int(r["success"]) for r in rows)
    total = sum(r["total"] for r in rows)
    seconds = sum(r["seconds"] for r in rows)
    overhead = seconds - sum(r["inference_seconds"] for r in rows)
    price = seconds * .20 / 3600
    per_success = f"{price/completed:.6f}" if completed else "n/a"
    print(f'| {rows[0]["tool"]} | {completed}/{count} | {total:,} | {seconds:.2f} | '
          f'{overhead:.3f} | {price:.6f} | {per_success} |')


def main():
    report(ROOT/"workflows.jsonl")
    workflows = read("workflows.jsonl")
    assert Counter(r["tool"] for r in workflows) == {arm:len(CASES) for arm in ARMS}
    for arm in ARMS:
        rows = [r for r in workflows if r["tool"] == arm]
        for row in rows:
            assert len(row["turns"]) <= 3
            if row["success"]:
                assert len(row["turns"]) == 3
            for step, turn in enumerate(row["turns"]):
                assert turn["prompt"].startswith("Goal: "+CASES[row["task"]][1]+"\n")
                meta = turn["observation"]
                if step == 0 or arm in ("baseline", "upstream", "full"):
                    assert meta["kind"] == "full"
                if arm in ("full", "observe"):
                    assert meta["revision"] > 0
        aggregate(rows)
    decisions = read("numbering.jsonl")
    assert len({(t["model"], t["server"]) for r in workflows+decisions for t in r["turns"]}) == 1
    assert len(decisions) == 3 * len(tasks)
    for tool in ["Previous","agent-browser","Retina"]:
        group = [r for r in decisions if r["tool"] == tool]
        assert [r["task"] for r in group] == list(range(len(tasks)))
        for row in group:
            expected = "-".join(map(str, tasks[row["task"]][-1]))
            assert row["success"] == (row["result"] == expected and row["error"] is None)
            assert all(t["total"] == t["input"]+t["output"] for t in row["turns"])
            for key in ("input","output","total"):
                assert row[key] == sum(t[key] for t in row["turns"])
            if tool == "Retina":
                assert len(set(row["revisions"])) == len(row["turns"])
        aggregate(group)
    control = [r for r in read("rerun-normalized.jsonl") if r["tool"] == "Retina"]
    current = [r for r in decisions if r["tool"] == "Retina"]
    for field in ("prompt", "answer"):
        assert [t[field] for r in control for t in r["turns"]] == [
            t[field] for r in current for t in r["turns"]]
    sizes = json.loads((ROOT/"updates.json").read_text())
    assert set(sizes) == {"20","200"}
    for size, measurements in sizes.items():
        assert set(measurements) == {"upstream", "upstream-delta", "full", "observe"}
        for arm, data in measurements.items():
            assert len(data["samples"]) == 11
            for key in ("ms","received","presented"):
                assert data[key] == median(s[key] for s in data["samples"]) > 0
            print(size, arm, data["ms"], data["received"], data["presented"])


if __name__ == "__main__":
    main()
