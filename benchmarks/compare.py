"""Validate and summarize the three-way runs. Each task has a single independent grade."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
from paired import tasks
from forms import cases

root = Path(__file__).parent
tools = ["Previous", "Retina", "agent-browser"]
rate = 0.20 / 3600
for experiment, count in [("native", len(tasks)), ("normalized", len(tasks)), ("forms", len(cases))]:
    groups = defaultdict(list)
    rows = [json.loads(line) for line in (root / f"rerun-{experiment}.jsonl").read_text().splitlines()]
    assert len(rows) == count * len(tools)
    for row in rows:
        assert row["tool"] in tools
        expected = (cases[row["task"]][2] if experiment == "forms"
                    else "-".join(map(str, tasks[row["task"]][-1])))
        assert row["success"] == (row["result"] == expected)
        assert 0 < row["inference_seconds"] <= row["seconds"]
        for key in ("input", "output", "total"):
            assert row[key] == sum(t[key] for t in row["turns"])
        assert all(t["total"] == t["input"] + t["output"] for t in row["turns"])
        assert row["total"] == row["input"] + row["output"]
        groups[row["tool"]].append(row)
    assert len({(t["model"], t["server"]) for r in rows for t in r["turns"]}) == 1
    print(experiment)
    for tool in tools:
        group = groups[tool]
        assert [r["task"] for r in group] == list(range(count))
        successes = sum(r["success"] for r in group)
        start = sum(r["seconds"] for r in group)
        overhead = start - sum(r["inference_seconds"] for r in group)
        counts = " | ".join(str(sum(r[k] for r in group)) for k in ("input", "output", "total"))
        print(f"| {tool} | {successes}/{count} | {counts} | {start:.3f} | {overhead:.3f} | {start*rate:.6f} |")
    if experiment == "normalized":
        for idx in range(count):
            prompts = {tuple(t["prompt"] for t in groups[tool][idx]["turns"]) for tool in tools}
            assert len(prompts) == 1 and len(next(iter(prompts))) == 2

            answers = {tuple(t["answer"] for t in groups[tool][idx]["turns"]) for tool in tools}
            assert len(answers) == 1

timings = json.loads((root / "rerun-scoped.json").read_text())
assert set(timings) == {"0", "500", "2000"}
for size, results in timings.items():
    assert set(results) == set(tools)
    for tool, readings in results.items():
        assert set(readings) == {"title", "json_title", "panel"}
        for reading in readings.values():
            samples = reading["ms"]
            assert len(samples) == 11 and min(samples) > 0
            assert reading["median"] == median(samples)
