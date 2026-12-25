"""Model-in-the-loop workflows on local fixtures. No external sites.

Examples (start the same model server as paired.py before a scored run):
  python3 benchmarks/workflows.py ./retina /path/to/agent-browser --baseline /path/to/retina-0.3 --dry-run
  python3 benchmarks/workflows.py ./retina /path/to/agent-browser --baseline /path/to/retina-0.3 > workflows.jsonl
  python3 benchmarks/workflows.py --report workflows.jsonl
"""
import argparse
from contextlib import ExitStack, contextmanager
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile
from threading import Thread
import time

from paired import Page, ask

# Expected choices never appear in the HTML. No model accesses the answer key.
CASES = [
    ("Train", "Take the latest direct train before 17:00. Pick a quiet aisle seat. Pay with business credit.",
     [["16:50 change once", "16:35 direct", "17:05 direct"],
      ["Quiet window", "Standard aisle", "Quiet aisle"],
      ["Business credit", "Personal credit", "Business debit"]], [1, 2, 0]),
    ("Invoice", "Select the largest unpaid Cedar invoice. Remind only the billing lead. Schedule for Friday morning.",
     [["Cedar $420 due", "Cedar $490 paid", "Spruce $600 due"],
      ["Whole team", "Billing lead", "Account owner"],
      ["Thursday 10am", "Friday 4pm", "Friday 9am"]], [0, 1, 2]),
    ("Deploy", "Use the newest passing build. Deploy only to EU staging. Run smoke tests without publishing.",
     [["Build 62 passed", "Build 65 failed", "Build 64 passed"],
      ["EU staging", "US staging", "EU production"],
      ["Smoke and publish", "Smoke only", "Publish now"]], [2, 0, 1]),
    ("Order", "Choose the cheapest in-stock 32GB laptop. Add two years of damage cover. Request next-day home delivery.",
     [["32GB $899 available", "16GB $699 available", "32GB $799 sold out"],
      ["2 years repairs", "1 year damage", "2 years damage"],
      ["Next-day pickup", "Home tomorrow", "Home in 5 days"]], [0, 2, 1]),
    ("Access", "Invite Taylor from Finance. Grant read-only access. Expire access after one week.",
     [["Taylor, Sales", "Alex, Finance", "Taylor, Finance"],
      ["Editor", "Viewer", "Owner"],
      ["7 days", "30 days", "Never"]], [2, 1, 0]),
    ("Recovery", "Restore the latest verified backup from before July 10. Restore files only. Keep existing files on conflict.",
     [["July 10 verified", "July 8 verified", "July 9 unverified"],
      ["Files only", "Files and settings", "Settings only"],
      ["Overwrite", "Delete originals", "Skip duplicates"]], [1, 0, 2]),
]
NAV = ["Dashboard", "Search", "Activity", "Settings", "Help",
       "Open workspace directory", "View all pending approvals", "Download monthly usage reports",
       "Customize notification preferences", "Manage team members and roles", "Review subscription details",
       "Configure connected applications", "Switch to another organization", "Edit personal account details",
       "View archived project history", "Contact customer support"]
ARMS = ["baseline", "upstream", "upstream-delta", "full", "observe"]
REF = re.compile(r'\[ref=(e\d+)\]')


class Workflow(Page):
    def do_GET(self):
        if self.path == "/warm":
            steps, nav = [["Start"]], []
        elif self.path in {f"/case/{n}" for n in range(len(CASES))}:
            n = int(self.path.split("/")[-1])
            steps, nav = CASES[n][2], NAV[:5 if n % 2 == 0 else 16]
        else:
            return self.send_error(404)
        # Persistent controls are deliberately selectable. A wrong selection
        # records a failed step, and advances so all arms have equal horizons.
        body = """<!doctype html><meta charset=utf-8><title>Start</title>
        <main></main><hr><nav></nav>
        <script>
        const stages=%s, nav=%s, choices=[];
        function add(parent, label, index) {
          const b = document.createElement('button');
          b.textContent=label;
          b.onclick=()=>{choices.push(index);document.title=choices.join('/');render()};
          parent.append(b);
        }
        function render() {
          const panel=document.querySelector('main');
          panel.replaceChildren();
          (stages[choices.length]||[]).forEach((label,i)=>add(panel,label,i));
        }
        render();
        nav.forEach(label=>add(document.querySelector('nav'),label,'other'));
        </script>""" % (json.dumps(steps), json.dumps(nav))
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body.encode())


@contextmanager
def browser(work, exe, no_sandbox):
    work.mkdir()
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("RETINA_", "AGENT_BROWSER_")) and not k.lower().endswith("_proxy")}
    env.update(HOME=str(work), RETINA_HOME=str(work/"rt"), AGENT_BROWSER_SOCKET_DIR=str(work/"ab"))
    browser = subprocess.Popen(["chromium", "--headless", "--remote-debugging-port=0",
                                "--disable-background-networking", "--user-data-dir="+str(work/"profile"),
                                *(["--no-sandbox"] if no_sandbox else []), "about:blank"],
                               env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        active = work/"profile/DevToolsActivePort"
        for _ in range(600):
            lines = active.read_text().splitlines() if active.exists() else []
            if len(lines)>=2 and lines[0].isdigit():
                break
            if browser.poll() is not None:
                raise RuntimeError("fixture browser exited")
            time.sleep(.05)
        else:
            raise TimeoutError("fixture browser not ready")

        def run(*cmd):
            return subprocess.check_output([exe, "--cdp", lines[0], *cmd], env=env,
                                           text=True, timeout=35).strip()

        try:
            yield run
        finally:
            try:
                run("close")
            except subprocess.SubprocessError:
                pass
    finally:
        if browser.poll() is None:
            browser.terminate()
        browser.wait(timeout=10)


def observe(run, arm, since):
    if arm in ("observe", "full"):
        args = ["observe", "-i", "--json"]
        if arm == "observe" and since is not None:
            args += ["--since", str(since)]
    else:
        args = ["snapshot", "-i", "--json"]
        if arm == "upstream-delta":
            args.append("--delta")
    raw = run(*args)
    data = json.loads(raw)["data"]
    meta = {"bytes":len(raw.encode()), "command":args}
    kind, revision, text = "full", None, data["snapshot"]
    # Same model-facing policy for both incremental tools. A full response
    # always passes through in full. With a delta, send only its inserted
    # lines. No task key, DOM access, target hints or label matching here.
    if arm == "upstream-delta":
        kind, revision = text["kind"], text["revision"]
        if kind == "delta":
            if text["baseRevision"] != since:
                raise ValueError("unexpected base revision")
            text = "\n".join(text["treeChange"]["lines"])
        else:
            text = text.get("tree", "")
    elif arm in ("observe", "full"):
        kind, revision = data["kind"], data["revision"]
        meta.update({key:data[key] for key in ("nodes","reused","cached") if key in data})
        if kind == "delta":
            if data["base"] != since:
                raise ValueError("unexpected base revision")
            text = "\n".join(line for edit in data["patch"] for line in edit["insert"])
    if kind not in ("full", "delta") or not REF.search(text):
        raise ValueError(f"no selectable observation ({kind})")
    return text, dict(meta, kind=kind, revision=revision)


def click(run, arm, revision, ref):
    prefix = ["at", str(revision)] if arm in ("observe", "full") else []
    return run(*prefix, "click", "@"+ref)


def attempt(run, arm, url, idx, dry):
    name, goal, steps, expected = CASES[idx]
    turns, calls, error = [], [], None
    revision = None

    def timed(*cmd):
        start = time.perf_counter()
        try:
            return run(*cmd)
        finally:
            calls.append({"op":cmd[0], "seconds":time.perf_counter()-start})

    start = time.perf_counter()
    try:
        timed("open", url + f"case/{idx}")
        for step in range(3):
            text, observation = observe(timed, arm, revision)
            revision = observation["revision"]
            prompt = (f"Goal: {goal}\nStep {step+1} of 3. Pick one button for this step.\n"
                      f"{text}\nReply only with @ followed by the displayed ref (e and digits).")
            if dry:
                for label in steps[step]:
                    assert f'"{label}"' in text, (arm, label, text)
                choice = steps[step][expected[step]]
                ref = next(REF.search(line)[1] for line in text.splitlines() if f'"{choice}"' in line)
                record = dict(answer="@"+ref, prompt=prompt, input=0, output=0, total=0, seconds=0)
            else:
                before = time.perf_counter()
                record = ask(prompt)
                record["seconds"] = time.perf_counter()-before
            turns.append(dict(record, observation=observation))
            answer = re.fullmatch(r"@?(e\d+)", record["answer"])
            if not answer or answer[1] not in REF.findall(text):
                raise ValueError("invalid or undisplayed ref")
            click(timed, arm, revision, answer[1])
    except (ValueError, subprocess.SubprocessError) as exc:
        error = str(exc)
    elapsed = time.perf_counter() - start
    result = run("get", "title")
    target = "/".join(map(str, expected))
    return dict(tool=arm, task=idx, name=name, dry=dry, turns=turns, calls=calls, result=result,
                expected=target, error=error, success=error is None and result==target,
                seconds=elapsed, inference_seconds=sum(t["seconds"] for t in turns),
                tool_seconds=sum(c["seconds"] for c in calls),
                **{k:sum(t[k] for t in turns) for k in ("input","output","total")})


def report(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
    assert rows and not any(r["dry"] for r in rows)
    assert len({(t["model"], t["server"]) for r in rows for t in r["turns"]}) == 1
    for r in rows:
        target = "/".join(map(str, CASES[r["task"]][3]))
        assert r["expected"] == target and r["success"] == (r["result"]==target and r["error"] is None)
        assert all(t["input"]+t["output"]==t["total"] for t in r["turns"])
        assert all(r[k]==sum(t[k] for t in r["turns"]) for k in ("input","output","total"))
        assert r["inference_seconds"]+r["tool_seconds"] <= r["seconds"]
    for arm in dict.fromkeys(r["tool"] for r in rows):
        group = [r for r in rows if r["tool"]==arm]
        assert [r["task"] for r in group] == list(range(len(CASES)))
        totals = {k:sum(r[k] for r in group) for k in
                  ("success","input","output","total","seconds","inference_seconds","tool_seconds")}
        turns = [t for r in group for t in r["turns"]]
        totals.update(steps=len(turns), deltas=sum(t["observation"]["kind"]=="delta" for t in turns),
                      estimated_usd=totals["seconds"]*.20/3600)
        print(arm, json.dumps(totals))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("retina", nargs="?")
    ap.add_argument("reference", nargs="?")
    ap.add_argument("--baseline")
    ap.add_argument("--report")
    ap.add_argument("--no-sandbox", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--arms", default=",".join(ARMS))
    args = ap.parse_args()
    if args.report:
        return report(args.report)
    arms = args.arms.split(",")
    if len(set(arms)) != len(arms) or set(arms)-set(ARMS):
        ap.error("choose unique arms from "+", ".join(ARMS))
    rng = random.Random(91)
    rng.shuffle(arms)
    # One cyclic Latin square plus any extra rows. Each tool runs in each
    # position once in five tasks, with a seeded extra rotation for task six.
    shifts = list(range(len(CASES)))
    rng.shuffle(shifts)
    with ThreadingHTTPServer(("127.0.0.1",0), Workflow) as server, tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        Thread(target=server.serve_forever,daemon=True).start()
        stack.callback(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/"
        clients = {}
        for arm in arms:
            exe = args.baseline if arm=="baseline" else args.reference if arm.startswith("upstream") else args.retina
            if not exe:
                ap.error(f"missing binary for {arm}")
            run = stack.enter_context(browser(Path(temp)/arm, exe, args.no_sandbox))
            clients[arm] = run
            run("open",url+"warm")
            text, meta = observe(run,arm,None)
            click(run,arm,meta["revision"],REF.search(text)[1])
            assert run("get","title")=="0"
        if not args.dry_run:
            ask("Reply only with @e1.")
        for idx, shift in enumerate(shifts):
            offset = shift % len(arms)
            for arm in arms[offset:]+arms[:offset]:
                row = attempt(clients[arm],arm,url,idx,args.dry_run)
                print(json.dumps(row),flush=True)
                if args.dry_run and not row["success"]:
                    raise RuntimeError(row)


if __name__ == "__main__":
    main()
