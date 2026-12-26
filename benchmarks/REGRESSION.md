# Can a saved browser check catch a bad discount?

[Watch the recording](../docs/demo.mp4) · [Model input and output](checkout-agent.json) · [Saved check](discount.json) · [Runner](regression.py) · [80 observations](regression.jsonl)

A local $100 checkout displays “SAVE20 applied / −$20” on both builds. The broken version charges $90. The corrected version charges $80. The test reads the rendered total after clicking Apply. Checking the success message alone would miss this bug.

## One model decision

A Python agent sends Retina’s interactive snapshot to a local Qwen3-VL-2B-Instruct Q4_K_M text session through llama.cpp. The task specifies the coupon, action order and expected price. The model chooses the two controls. Its output grammar permits any pair of e-number references. The recorded response was @e7 @e8 using 48 input and 8 output tokens. These figures cover the recorded decision only. Earlier prompt experiments with free-form commands produced invalid arguments, so the recorded version limits the model to selecting controls.

The harness checks that the selected references match Code and Apply and rejects any other action plan. It saves the labels and expected total in discount.json so fresh snapshots can use different numbers. Python calls Retina and compares the result. It stops the model after the first verdict and checks the local port is closed. Both subsequent passes use the saved file. The two local builds were prepared in advance. The model did not write the patch. This is a small, constrained agent demonstration, not a test of autonomous bug fixing.

## Replay results

| CLI | Broken build, median | Fixed build, median | Bugs detected | Fixes verified |
|---|---:|---:|---:|---:|
| Retina 0.7.0 (Blood) | 140.35 ms | 134.86 ms | 20/20 | 20/20 |
| agent-browser 0.45.1 (Rust) | 243.93 ms | 248.14 ms | 20/20 | 20/20 |

Both used zero AI calls and incurred zero API cost during replay. These are repeated measurements of one local test. They measure CLI and browser overhead on this host. They do not measure general agent accuracy or performance on remote sites.

Each tool connected over CDP to its own warm headless Chromium 156.0.8078.79 profile. The same Python runner opened a build, took an interactive snapshot, resolved labels, filled the field, clicked Apply and read and compared the total. Each tool warmed up once per build. We alternated which tool ran first and balanced that order within each build. Time excludes browser startup, model planning, video capture and the deliberate pauses in the film. We repeated the benchmark after recording finished to avoid capture load. The table and raw data use that second run.

## Reproduce

From this directory with Python 3, Chromium and both binaries installed, run the following. No model server is needed. The isolated container used --no-sandbox for its temporary Chromium profiles. Keep the sandbox enabled where available.

```sh
python3 regression.py ../retina /path/to/agent-browser > local.jsonl
python3 - local.jsonl <<'PY'
import json, statistics, sys
rows = list(map(json.loads, open(sys.argv[1])))
for tool in ['Retina', 'agent-browser']:
    for build in ['bug', 'fixed']:
        group = [r for r in rows if r['tool']==tool and r['build']==build]
        assert len(group)==20
        print(tool, build, sum(r['correct'] for r in group), 'correct, median ms',
              round(statistics.median(r['ms'] for r in group), 2))
PY
```
