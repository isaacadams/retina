"""Local review probes for both Retina builds. No external sites or saved sessions."""
import re
import errno
import json
import os
import random
import statistics
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

exe = Path(os.getenv("REVIEW_BIN", Path(__file__).resolve().parents[1] / "retina")).resolve()


def run(*args, stdin="", check=True):
    start = time.perf_counter_ns()
    proc = subprocess.run([exe, *args], input=stdin, text=True, capture_output=True,
                          env=env, timeout=30, check=check)
    return dict(status=proc.returncode, output=proc.stdout.strip(), error=proc.stderr.strip(),
                ms=round((time.perf_counter_ns()-start)/1e6, 3))


def page(size):
    run("eval", f"""document.body.innerHTML='<section id="panel"><button>Save</button></section>'
        + '<div>Background text</div>'.repeat({size}); true""")


def sample():
    # Keep the returned control identical, vary only the irrelevant siblings.
    series = {"title": ["get", "title"], "json_title": ["--json", "get", "title"],
              "snapshot": ["snapshot", "-i", "-s", "#panel"]}
    data = {}
    rng = random.Random(147)
    for size in (0, 500, 2000):
        page(size)
        rows = {k: [] for k in series}
        for i in range(12):
            for k in rng.sample(list(series), len(series)):
                result = run(*series[k])
                if k == "snapshot":
                    assert re.sub(r"ref=e\d+", "ref=e1", result["output"]) == '- button "Save" [ref=e1]', result
                if i:
                    rows[k].append(result["ms"])
        data[size] = {k: dict(median_ms=statistics.median(v), samples_ms=v)
                      for k,v in rows.items()}
    return data


@contextmanager
def scratch():
    tmp = tempfile.TemporaryDirectory()
    try:
        yield tmp.name
    finally:
        # Browser shutdown can outlast both the command and the profile lock.
        for attempt in range(20):
            try:
                tmp.cleanup()
                break
            except OSError as exc:
                if exc.errno != errno.ENOTEMPTY or attempt == 19:
                    raise
                time.sleep(.1)


with scratch() as root:
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("RETINA_", "AGENT_BROWSER_"))}
    env.update(HOME=root, RETINA_HOME=str(Path(root)/"rt"))
    flags = ["--args", "--no-sandbox"] if os.getenv("TEST_NO_SANDBOX") else []
    try:
        run(*flags, "open", "about:blank")
        results = {"profile": sample()}
        page(0)
        results["snapshot_before"] = run("snapshot", "-i")
        run("eval", """document.body.innerHTML='<button>Cancel</button><button>Save</button>';
            document.body.onclick=e=>document.title=e.target.textContent;true""")
        results["snapshot_after"] = run("snapshot", "-i")
        ref = re.search(r"ref=(e\d+)", results["snapshot_before"]["output"])[1]
        results["old_click"] = run("click", "@"+ref, check=False)
        results["old_reference_target"] = run("get", "title")
        results["invalid_readiness"] = run("open", "about:blank", "--wait-until", "typo", check=False)
        results["late_condition"] = run("wait", "--fn", "new Promise(r=>setTimeout(()=>r(true),300))",
                                        "--timeout", "50", check=False)
        for label, options in [("plain", []), ("json", ["--json"])]:
            results[label+"_stdin"] = run(*options, "eval", "--stdin", stdin="40+2", check=False)
        results["ignored_session_subcommand"] = run("session", "typo", check=False)
        results["ignored_tab_argument"] = run("tab", "list", "typo", check=False)
        print(json.dumps(results, indent=2))
    finally:
        run("close", check=False)
        time.sleep(.5)
