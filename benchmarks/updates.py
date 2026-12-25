"""Measure identical one-field edits independently of inference. Run from repo root."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import random
from statistics import median
import tempfile
import time
from workflows import browser, observe

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("retina")
ap.add_argument("reference")
ap.add_argument("--no-sandbox", action="store_true")
args = ap.parse_args()
rng = random.Random(71)
results = {}
with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
    clients = {name:stack.enter_context(browser(Path(tmp)/name, exe, args.no_sandbox))
               for name, exe in [("upstream",args.reference),("upstream-delta",args.reference),
                                 ("full",args.retina),("observe",args.retina)]}
    for size in (20, 200):
        data = {arm:[] for arm in clients}
        revisions = {}
        for arm, run in clients.items():
            run("open", "about:blank")
            run("eval", f"""document.body.replaceChildren();for(let i=0;i<{size};i++){{
                let b=document.createElement('button'); b.textContent='Row '+i; document.body.append(b)
            }};true""")
            text, m = observe(run, arm, None)
            assert text.count("ref=e") == size, (arm,text[:200])
            revisions[arm] = m['revision']
        for i in range(12):
            for arm in rng.sample(list(clients),len(clients)):
                run = clients[arm]
                value = f"Adjusted {i}"
                run("eval", f"document.querySelectorAll('button')[{size//2}].textContent='{value}';true")
                start = time.perf_counter_ns()
                text, m = observe(run, arm, revisions[arm])
                elapsed = (time.perf_counter_ns()-start)/1e6
                assert value in text and f'Adjusted {i-1}"' not in text, (arm, text[:200])
                revisions[arm] = m['revision']
                if i:
                    data[arm].append(dict(ms=round(elapsed,3), received=m["bytes"],
                                          presented=len(text.encode()),kind=m["kind"],reused=m.get("reused")))
        results[size] = {arm:dict(samples=group, **{key:median(item[key] for item in group)
                             for key in ("ms","received","presented")}) for arm,group in data.items()}
print(json.dumps(results,indent=2))
