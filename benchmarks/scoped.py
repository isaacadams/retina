"""Interleave equivalent one-button queries across three dedicated warm sessions."""
import json
import random
import re
from statistics import median
import time

from paired import main, Page


def measure(runners, url):
    rng = random.Random(147)
    jobs = {"title": ["get", "title"], "json_title": ["--json", "get", "title"],
            "panel": ["snapshot", "-i", "-s", "#panel"]}
    data = {}
    for size in (0, 500, 2000):
        rows = {tool: {job: [] for job in jobs} for tool in runners}
        for run in runners.values():
            run("open", url + "0")
            run("eval", f"""document.body.innerHTML='<section id="panel"><button>Save</button></section>'
                + '<div>Background text</div>'.repeat({size}); true""")
        for trial in range(12):
            for job in rng.sample(list(jobs), len(jobs)):
                for tool in rng.sample(list(runners), len(runners)):
                    start = time.perf_counter_ns()
                    response = runners[tool](*jobs[job])
                    elapsed = (time.perf_counter_ns() - start) / 1e6
                    if job == "panel":
                        assert re.fullmatch(r'- button "Save" \[ref=e[0-9]+\]', response), (tool, response)
                    elif job == "json_title":
                        assert json.loads(response)["data"]["title"] == "Start", (tool, response)
                    else:
                        assert response == "Start", (tool, response)
                    if trial:
                        rows[tool][job].append(round(elapsed, 3))
        data[size] = {tool: {job: dict(ms=times, median=median(times)) for job, times in samples.items()}
                      for tool, samples in rows.items()}
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main(Page, benchmark=measure)
