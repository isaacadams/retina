# Can a saved browser check catch a bad discount?

[Watch the recording](../docs/demo.mp4) · [Model input and output](checkout-agent.json) · [Saved check](discount.json) · [Runner](regression.py) · [80 observations](regression.jsonl)

A local $100 checkout displays “SAVE20 applied / −$20” on both builds. The broken version charges $90. The corrected version charges $80. The test reads the rendered total after clicking Apply. Checking the success message alone would miss this bug.

## What the agent did

The two recorded segments used local Qwen3-VL-2B-Instruct Q4_K_M in text mode with llama.cpp. The Python harness supplies the task, expected price, permitted actions and sequence of steps. It does not supply a patch. The model selected the controls, diagnosed the failing calculation and wrote the replacement expression. It made four calls totaling 921 tokens in this take. This excludes development attempts.

1. [Reproduce](checkout-agent.json) · 60 tokens. Qwen selects two references from Retina’s live snapshot. The harness checks their labels, calls Retina, then reads both the coupon message and the displayed charge.
2. [Repair](repair/edit.json) · 506 tokens. The model received the observed failure and [JavaScript](repair/before.js). Its free-text [diagnosis](repair/diagnosis.json) quotes the faulty line and ends at the token limit. After retries, a follow-up call (295 tokens) selected both operands and the operator from the two parameter names and four arithmetic operators. The harness matches the original line from the diagnosis and applies the returned statement. It writes the [diff](repair/fix.diff) to the same file served to Chromium.
3. [Verify](repair/verify.json) · 60 tokens. On reload, Qwen selects fresh controls. A passing verdict saves [discount.json](discount.json). The harness shuts down the dedicated server and verifies its port is closed.
4. [Replay](repair/timing) · zero model calls. The same page is reloaded. The script resolves the saved labels against new references, applies the coupon and reads the price again. [Additional checks](repair/extra.json) cover different prices and invalid codes.

This is one successful repair of a deliberately faulty small store. I restored the faulty file after failed attempts and narrowed the output grammar. See [retry details](repair/README.md). The film shortens waits. It does not measure first-attempt repair reliability.

### Capture setup

The [monitor](repair/take.py) and [model client](repair/plan.py) document the workflow. In an isolated scratch directory copy index.html and before.js into web/ as index.html and pricing.js. Serve web/ on 127.0.0.1 port 8913. Use a dedicated 1920×1080 X11 display with disposable Chromium on loopback CDP port 9448, window size 810×980 at 1030,52. Set PYTHONPATH to the absolute benchmarks directory and put Retina on PATH. Use Python 3 with Tk, Pillow and FFmpeg. Start llama.cpp with the Q4_K_M model, four CPU threads, context 4096, one slot, --no-cache-prompt --no-warmup and port 18755. See repair/README.md before running take.py or continue.py with MODEL_PID set to that dedicated llama-server PID. It terminates that process after verification. Run only in a disposable test environment. The harness is specific to this fixture and model outputs can vary.

## Replay results

| CLI | Broken build, median | Fixed build, median | Bugs detected | Fixes verified |
|---|---:|---:|---:|---:|
| Retina 0.7.0 (Blood) | 133.36 ms | 133.71 ms | 20/20 | 20/20 |
| agent-browser 0.45.1 (Rust) | 235.83 ms | 238.14 ms | 20/20 | 20/20 |

Both used zero AI calls and incurred zero API cost during replay. These are repeated measurements of one local test. They measure CLI and browser overhead on this host. They do not measure general agent accuracy or performance on remote sites.

Each tool connected over CDP to its own warm headless Chromium 156.0.8078.79 profile. The same Python runner opened a build, took an interactive snapshot, resolved labels, filled the field, clicked Apply and read and compared the total. Each tool warmed up once per build. We alternated which tool ran first and balanced that order within each build. Time excludes browser startup, model planning, video capture and the deliberate pauses in the film. For timing, the server embeds the corresponding original or model-edited JavaScript in otherwise identical HTML to avoid stale asset caches. Recording and model inference had ended.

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
