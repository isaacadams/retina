"""Paired model runs on synthetic browser tasks. Never use review automation on real sites."""
import argparse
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

from adaptive import Challenge, view
from workflows import browser, click, REF
from paired import ask
from enforcement_cases import CASES

ARMS = ["enforce", "constraints", "upstream-main", "upstream-delta"]


class Fixture(Challenge):
    cases = CASES


def observe_step(run, arm, revision, goal):
    if arm != "enforce":
        return view(run, arm, revision, goal, False)
    cmd = ["observe", "-i", "--json", "--adaptive", "--goal", goal, "--enforce"]
    if revision is not None:
        cmd.extend(["--since", str(revision)])
    try:
        raw = run(*cmd)
    except subprocess.CalledProcessError as exc:
        # Non-quantitative steps still require a model choice. Only this
        # specific CLI error allows the fixture runner to request a fresh view.
        if "unsupported constraint goal" not in (exc.output or ""):
            raise
        text, meta = view(run, "adaptive", revision, goal, False)
        return text, dict(meta, unsupported=True)
    data = json.loads(raw)["data"]
    if data["kind"] != "full" and data["base"] != revision:
        raise ValueError("revision mismatch")
    meta = {k:data[k] for k in ("revision","kind","selection","enforcement")}
    text = data["context"]
    # For these local pages only, when no eligible control exists, let the
    # model inspect the ambiguous choices. Never retry a refused click.
    if not REF.search(text) and data["enforcement"]["review"]:
        if data["kind"] != "full":
            cmd = cmd[:cmd.index("--since")]
            raw = run(*cmd)
            data = json.loads(raw)["data"]
            meta = {k:data[k] for k in ("revision","kind","selection","enforcement")}
        review = set(data["enforcement"]["review"])
        text = "\n".join(line for line in data["snapshot"].splitlines()
                         if REF.search(line) and REF.search(line)[1] in review)
        meta["reviewed"] = True
    return text, dict(meta, command=cmd, bytes=len(raw.encode()))


def prompt_for(goal, step, text):
    return (f"Goal: {goal}\nStep {step+1} of 5. Pick one button for this step.\n"
            f"{text}\nReply only with @ followed by the displayed ref (e and digits).")


def attempt(run, arm, idx, url, dry):
    name, goals, stages, key = CASES[idx]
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
        for step, goal in enumerate(goals):
            text, meta = observe_step(timed, arm, revision, goal)
            revision = meta["revision"]
            prompt = prompt_for(goal, step, text)
            if not REF.search(text):
                raise ValueError("no choices")
            if dry:
                choice = stages[step][key[step]]
                assert f'"{choice}"' in text, (arm, name, goal, choice, text)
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
            if meta.get("reviewed"):
                timed("at",str(revision),"--allow-ambiguous","click","@"+answer[1])
            else:
                click(timed,"observe" if arm in ("enforce","constraints") else arm,revision,answer[1])
    except (ValueError,subprocess.SubprocessError) as exc:
        error = str(exc)
    elapsed = time.perf_counter()-start
    result = run("get","title")
    target = "/".join(map(str,key))
    return dict(tool=arm,task=idx,name=name,dry=dry,turns=turns,calls=calls,result=result,
                expected=target,error=error,success=error is None and result==target,
                seconds=elapsed,inference_seconds=sum(t["seconds"] for t in turns),
                tool_seconds=sum(c["seconds"] for c in calls),
                **{k:sum(t[k] for t in turns) for k in ("input","output","total")})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("retina")
    ap.add_argument("v06")
    ap.add_argument("upstream")
    ap.add_argument("--dry-run",action="store_true")
    ap.add_argument("--no-sandbox",action="store_true")
    args = ap.parse_args()
    arms = ARMS.copy()
    rng = random.Random(157)
    rng.shuffle(arms)
    shifts = list(range(len(CASES)))
    rng.shuffle(shifts)
    with ThreadingHTTPServer(("127.0.0.1",0), Fixture) as server, tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        Thread(target=server.serve_forever,daemon=True).start()
        stack.callback(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/"
        clients = {}
        for arm in arms:
            exe = args.retina if arm=="enforce" else args.v06 if arm=="constraints" else args.upstream
            run = stack.enter_context(browser(Path(temp)/arm,exe,args.no_sandbox))
            clients[arm] = run
            run("open", url+"warm")
            text, meta = view(run,"adaptive" if arm=="enforce" else arm,None,"Start",False)
            click(run,"observe" if arm in ("enforce","constraints") else arm,meta["revision"],REF.search(text)[1])
            assert run("get","title")=="0"
        if not args.dry_run:
            ask("Reply only with @e1.")
        for idx, shift in enumerate(shifts):
            offset = shift % len(arms)
            for arm in arms[offset:]+arms[:offset]:
                row = attempt(clients[arm],arm,idx,url,args.dry_run)
                print(json.dumps(row),flush=True)
                if args.dry_run and not row["success"]:
                    raise RuntimeError(row)


if __name__ == "__main__":
    main()
