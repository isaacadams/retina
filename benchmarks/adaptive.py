"""Compare model-selected actions on independent, local four-decision tasks.

Run from the repository root with the same model server as paired.py.
python3 benchmarks/adaptive.py ./retina /path/to/agent-browser --baseline /path/to/retina-0.4
Add --dry-run to exercise actions without scoring. Add --legacy to repeat workflows.py.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile
from threading import Thread
import time

from paired import Page, ask
from workflows import browser, click, observe, Workflow, CASES as LEGACY, NAV, REF


# Expected positions are balanced across all four slots and absent from the HTML.
# A stage changes either all four choices or two. Stable labels keep their DOM nodes.
CASES = [
    ("Workshop", "Book the earliest in-person class after 10am, then the latest online class before 4pm. "
     "Pick a laptop with at least 16GB and the lowest fee. Then pick a free monitor.",
     [["10am in person", "11am in person", "2pm in person", "3pm online"],
      ["4pm online", "1pm online", "2pm in person", "3pm online"],
      ["16GB laptop $8", "8GB laptop $3", "27in monitor $4", "32GB laptop $10"],
      ["24in monitor $2", "27in monitor $5", "22in monitor free", "32in monitor $6"]],
     [1, 3, 0, 2]),
    ("Research", "Open the most recent published survey. Filter to adults under 30. "
     "Export only anonymous rows as CSV, then share view access with the research lead.",
     [["Survey 2023 published", "Survey 2026 draft", "Survey 2024 published", "Survey 2025 published"],
      ["18 to 29", "All adults", "Under 18", "30 to 39"],
      ["Anonymous PDF", "Research lead view", "Anonymous CSV", "All rows CSV"],
      ["Anonymous PDF", "Research lead view", "Research team view", "Research lead edit"]],
     [3, 0, 2, 1]),
    ("Parts", "Order the cheapest available 2TB SSD. Add the fastest available USB hub. "
     "Ship to the office by Tuesday. Use a company card ending in 47.",
     [["1TB SSD $55", "10Gbps hub sold out", "2TB SSD $98", "2TB SSD $72 sold out"],
      ["1TB SSD $55", "5Gbps hub available", "1Gbps hub available", "2TB SSD $72 sold out"],
      ["Home Monday", "Office Wednesday", "Company card 1174", "Office Tuesday"],
      ["Company card 2847", "Personal card 9947", "Company card 1174", "Office Tuesday"]],
     [2, 1, 3, 0]),
    ("Dispatch", "Select the highest priority open East job (P1 first). Assign the nearest certified driver. "
     "Use the smallest van that carries 900kg. Choose a toll-free route under an hour.",
     [["East P1 open", "East P1 closed", "West P1 open", "East P3 open"],
      ["1km trainee", "9km certified", "4km certified", "6km certified"],
      ["800kg van", "950kg van", "1200kg van", "1000kg van"],
      ["45 min toll", "63 min free", "60 min free", "54 min free"]],
     [0, 2, 1, 3]),
    ("Venue", "Reserve the cheapest accessible room for 40 people. Add a wireless microphone. "
     "Invite Lee from Design, then Quinn from Operations.",
     [["50 seats stairs $40", "30 seats accessible $30", "45 seats accessible $65", "60 seats accessible $90"],
      ["Wireless microphone", "Wired microphone", "Projector", "Portable speaker"],
      ["Lee Sales", "Quinn Operations", "Quinn Design", "Lee Design"],
      ["Quinn Sales", "Quinn Operations", "Quinn Design", "Taylor Operations"]],
     [2, 0, 3, 1]),
    ("Travel", "Book a nonstop outbound arriving before 9am, then the latest nonstop return before 8pm. "
     "Rent the cheapest automatic with five seats. Add theft cover without roadside service.",
     [["Outbound 8am one stop", "Outbound 8:45am nonstop", "Outbound 9am nonstop", "Return 7pm nonstop"],
      ["Return 8pm nonstop", "Return 7:30pm one stop", "Outbound 9am nonstop", "Return 7pm nonstop"],
      ["5 seats manual $30", "4 seats automatic $35", "5 seats automatic $45", "6 seats automatic $55"],
      ["Theft only", "Theft and roadside", "Roadside only", "No cover"]],
     [1, 3, 2, 0]),
]

ARMS = ["upstream", "upstream-delta", "full", "observe", "adaptive"]
DELTAS = ("upstream-delta", "observe")


class Challenge(Page):
    cases = CASES

    def do_GET(self):
        if self.path == "/warm":
            stages, nav = [["Start"]], []
        elif self.path in {f"/case/{i}" for i in range(len(self.cases))}:
            i = int(self.path.split('/')[-1])
            stages, nav = self.cases[i][2], NAV[:(8, 12, 6, 10, 8, 12)[i % 6]]
        else:
            return self.send_error(404)
        # Every visible button is active. Wrong choices advance and leave a failed
        # step in the page title. No feedback or hidden success key reaches the model.
        body = """<!doctype html><meta charset=utf-8><title>Start</title>
        <main></main><hr><nav></nav>
        <script>
        const stages=%s, nav=%s, choices=[], panel=document.querySelector('main');
        function button(label,index) {
          const b=document.createElement('button');
          b.textContent=label;
          b.onclick=()=>{b.blur();choices.push(index);document.title=choices.join('/');render()};
          return b;
        }
        function render() {
          const next=stages[choices.length];
          if(!next){panel.replaceChildren();return}
          next.forEach((label,i)=>{
            const old=panel.children[i];
            if(!old)panel.append(button(label,i));
            else if(old.textContent!==label)old.replaceWith(button(label,i));
          });
        }
        render();
        nav.forEach(label=>document.querySelector('nav').append(button(label,'other')));
        </script>""" % (json.dumps(stages),json.dumps(nav))
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body.encode())


def view(run, arm, previous, goal, legacy):
    if arm == "upstream-main":
        # Separate site-aware control. The caller knows the page layout.
        cmd = ["snapshot", "-i", "-s", "main", "--json"]
        raw = run(*cmd)
        return json.loads(raw)["data"]["snapshot"], dict(kind="full", revision=None,
                                                        bytes=len(raw.encode()), command=cmd)
    if arm in ("adaptive","constraints"):
        cmd = ["observe", "-i", "--json", "--adaptive", "--goal", goal]
        if arm == "constraints":
            cmd.append("--constraints")
        if previous is not None:
            cmd.extend(["--since", str(previous)])
        raw = run(*cmd)
        data = json.loads(raw)["data"]
        text = data["context"]
        meta = {k:data[k] for k in ("revision","kind","selection")}
        if data["kind"] != "full" and data["base"] != previous:
            raise ValueError("adaptive base mismatch")
        return text, dict(meta, bytes=len(raw.encode()),command=cmd)
    text, meta = observe(run, arm, previous)
    if arm in DELTAS and not legacy and meta["kind"]=="delta" and len(REF.findall(text)) < 3:
        # A sparse patch can omit the next action. Symmetric refresh, based on
        # response shape only, never the labels, expected answer or task step.
        text, replacement = observe(run, "upstream" if arm=="upstream-delta" else "full", None)
        replacement["fallback"] = dict(reason="fewer than three refs", original=meta)
        replacement["bytes"] += meta["bytes"]
        if arm=="upstream-delta":
            # A regular upstream snapshot can replace its private delta baseline.
            replacement["revision"] = None
        meta = replacement
    return text, meta


def step_goal(goal, step, count):
    # Diagnostic only. These fixture instructions have one clause per action.
    # Use the literal clause, with no page, labels or answer key as inputs.
    parts = re.split(r"\. |, then ", goal)
    if len(parts) != count:
        raise ValueError("expected one clause per step")
    return parts[step]


def attempt(run, arm, case, idx, url, dry, legacy, split=False):
    name, goal, steps, expected = case
    turns, calls, error = [], [], None
    revision = None
    def timed(*cmd):
        start = time.perf_counter()
        try:
            return run(*cmd)
        finally:
            calls.append(dict(op=cmd[0],seconds=time.perf_counter()-start))
    start = time.perf_counter()
    try:
        timed("open", url+f"case/{idx}")
        for step, labels in enumerate(steps):
            hint = step_goal(goal, step, len(steps)) if split else goal
            text, meta = view(timed,arm,revision,hint,legacy)
            revision = meta["revision"]
            prompt = (f"Goal: {hint}\nStep {step+1} of {len(steps)}. Pick one button for this step.\n"
                      f"{text}\nReply only with @ followed by the displayed ref (e and digits).")
            if dry:
                for label in labels:
                    assert f'"{label}"' in text, (arm, name, step, label, text)
                choice = labels[expected[step]]
                ref = next(REF.search(line)[1] for line in text.splitlines() if f'"{choice}"' in line)
                record = dict(answer="@"+ref, prompt=prompt, input=0, output=0, total=0, seconds=0)
            else:
                before = time.perf_counter()
                record = ask(prompt)
                record["seconds"] = time.perf_counter()-before
            turns.append(dict(record,observation=meta))
            answer = re.fullmatch(r"@?(e\d+)",record["answer"])
            if not answer or answer[1] not in REF.findall(text):
                raise ValueError("invalid or undisplayed ref")
            click(timed,"observe" if arm in ("adaptive","constraints") else arm,revision,answer[1])
    except (ValueError,subprocess.SubprocessError) as exc:
        error = str(exc)
    elapsed = time.perf_counter() - start
    result = run("get","title")
    target = "/".join(map(str,expected))
    return dict(tool=arm,split=split,task=idx,name=name,legacy=legacy,dry=dry,turns=turns,calls=calls,result=result,
                expected=target,error=error,success=error is None and result==target,
                seconds=elapsed,inference_seconds=sum(t["seconds"] for t in turns),
                tool_seconds=sum(c["seconds"] for c in calls),
                **{k:sum(t[k] for t in turns) for k in ("input","output","total")})

def report(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
    assert rows and not any(r["dry"] for r in rows)
    assert len({(t["model"], t["server"]) for r in rows for t in r["turns"]}) == 1
    assert len({r["legacy"] for r in rows})==1
    cases = LEGACY if rows[0]["legacy"] else CASES
    for r in rows:
        target = "/".join(map(str, cases[r["task"]][3]))
        assert r["expected"] == target and r["success"] == (r["result"]==target and r["error"] is None)
        assert all(t["input"]+t["output"]==t["total"] for t in r["turns"])
        assert all(r[k]==sum(t[k] for t in r["turns"]) for k in ("input","output","total"))
        assert r["inference_seconds"]+r["tool_seconds"] <= r["seconds"]
    for arm in dict.fromkeys(r["tool"] for r in rows):
        group = [r for r in rows if r["tool"]==arm]
        assert [r["task"] for r in group] == list(range(len(cases)))
        totals = {k:sum(r[k] for r in group) for k in
                  ("success","input","output","total","seconds","inference_seconds","tool_seconds")}
        turns = [t for r in group for t in r["turns"]]
        # Count unanswered decisions as misses when a trial stops early.
        totals.update(decisions=sum(len(r["expected"].split("/")) for r in group),
                      correct_decisions=sum(a == b for r in group for a, b in
                                            zip(r["result"].split("/"), r["expected"].split("/"))),
                      steps=len(turns), deltas=sum(t["observation"]["kind"]=="delta" for t in turns),
                      fallbacks=sum("fallback" in t["observation"] for t in turns),
                      modes=dict(Counter(t["observation"].get("selection",{}).get("mode","default") for t in turns)),
                      bytes=sum(t["observation"]["bytes"] for t in turns),
                      estimated_usd=totals["seconds"]*.20/3600,
                      cost_per_success=totals["seconds"]*.20/3600/totals["success"] if totals["success"] else None)
        print(arm, json.dumps(totals))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("retina", nargs="?")
    ap.add_argument("reference", nargs="?")
    ap.add_argument("--baseline")
    ap.add_argument("--v05", help="optional frozen binary for the adaptive arm")
    ap.add_argument("--report")
    ap.add_argument("--split", action="store_true", help="use only the current goal clause for all tools")
    ap.add_argument("--legacy",action="store_true")
    ap.add_argument("--no-sandbox", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--arms", default=",".join(ARMS))
    args = ap.parse_args()
    if args.report:
        return report(args.report)
    arms = args.arms.split(",")
    if len(set(arms)) != len(arms) or set(arms)-set(ARMS + ["upstream-main","constraints"]):
        ap.error("choose unique arms from "+", ".join(ARMS + ["upstream-main","constraints"]))
    cases = LEGACY if args.legacy else CASES
    rng = random.Random(91)
    rng.shuffle(arms)
    # One cyclic Latin square plus any extra rows. Each tool runs in each
    # position once in five tasks, with a seeded extra rotation for task six.
    shifts = list(range(len(cases)))
    rng.shuffle(shifts)
    with ThreadingHTTPServer(("127.0.0.1",0), Workflow if args.legacy else Challenge) as server, tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        Thread(target=server.serve_forever,daemon=True).start()
        stack.callback(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/"
        clients = {}
        for arm in arms:
            exe = args.baseline if arm in ("full","observe") else args.reference if arm.startswith("upstream") else args.retina
            if arm == "adaptive" and args.v05:
                exe = args.v05
            if not exe:
                ap.error(f"missing binary for {arm}")
            run = stack.enter_context(browser(Path(temp)/arm, exe, args.no_sandbox))
            clients[arm] = run
            run("open",url+"warm")
            text, meta = view(run,arm,None,"Start",args.legacy)
            click(run,"observe" if arm in ("adaptive","constraints") else arm,meta["revision"],REF.search(text)[1])
            assert run("get","title")=="0"
        if not args.dry_run:
            ask("Reply only with @e1.")
        for idx, shift in enumerate(shifts):
            offset = shift % len(arms)
            for arm in arms[offset:]+arms[:offset]:
                row = attempt(clients[arm],arm,cases[idx],idx,url,args.dry_run,args.legacy,args.split)
                print(json.dumps(row),flush=True)
                if args.dry_run and not row["success"]:
                    raise RuntimeError(row)


if __name__ == "__main__":
    main()
