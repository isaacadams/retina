# Eight paired browser tasks

A local Qwen3-VL-2B model made two sequential decisions on each of eight local pages. Each decision used a fresh interactive accessibility snapshot. The model selected an element ref, the CLI clicked it, and the page recorded the actual selections. The score required both selections to be correct. The fixtures cover shopping, travel, billing, issue routing, storage, scheduling, testing and reservations. They simulate decisions without real transactions or external accounts.

## Results with each CLI's own references

| CLI | Completed | Input | Output | Total tokens | Wall seconds | Outside inference (s) | Est. USD | Est. USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina (Blood) | 5/8 | 1,622 | 64 | 1,686 | 21.466 | 0.723 | 0.001193 | 0.000239 |
| agent-browser (Rust) | 3/8 | 1,673 | 79 | 1,752 | 23.939 | 1.634 | 0.001330 | 0.000443 |

[All native-reference trials](trials.jsonl). Retina restarts at e1 for each snapshot. agent-browser kept increasing its numbers during the session. This affected both token count and model responses. Reusing short refs risks targeting the wrong element if the caller retains a stale ref. Discard old refs on every snapshot.

## Control with identical reference labels

After seeing this difference, we ran the same tasks again. The harness numbered visible refs from e1 for both tools and mapped each response back to the browser's original ref before clicking. All 16 paired prompts and model replies were identical. This controls for the presentation difference using the same tasks. It adds no new independent tasks.

| CLI | Completed | Input | Output | Total tokens | Wall seconds | Outside inference (s) | Est. USD | Est. USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina | 5/8 | 1,622 | 64 | 1,686 | 21.673 | 0.792 | 0.001204 | 0.000241 |
| agent-browser | 5/8 | 1,622 | 64 | 1,686 | 22.825 | 1.765 | 0.001268 | 0.000254 |

[All control trials](control.jsonl). The control shows no task accuracy or token advantage. Outside-inference time includes subprocess startup, browser work and harness overhead. The same model dominated wall time in both runs. One run per condition on eight synthetic tasks with a small local model does not establish general speed, cost or accuracy superiority. No live web, long-horizon planning, vision inputs, concurrent users, cold launch or provider billing was measured.

## Method

- [Retina 05175ac](https://github.com/isaacadams/retina/tree/05175ac96894a56d1a55386b5e496f02d2bbe482), Blood 0.0.22 release build, and npm @agent-browser/cli-linux-x64-gnu 0.45.1, native executable. Both attached via CDP to Chromium 156.0.8078.79 on a four-CPU Linux container. Each tool had a separate clean profile, browser and session, reused throughout each eight-task run. Both received the same warm-up. The first task was piloted during harness development. The final prompt uses no sample ref number.
- The order within pairs was balanced and shuffled with seed 91. Each step used a separate request containing the goal and snapshot, temperature 0, seed 451, maximum 16 generated tokens and no cached prompt tokens. A malformed reply failed the task without retries. Every trial contributed to the totals. Commands, task text and scoring keys are in [paired.py](paired.py).
- Timed from open to the final click, including requests to the model, excluding initial browser startup, warm-ups and the grader's title query. Total tokens are server-reported prompt plus completion tokens. API charges were **$0**. The dollar columns price measured duration at a hypothetical dedicated machine rate of $0.20/hour. Cost per success counts time spent on failures.
- Run llama.cpp b13705-b3c478156 with Qwen3VL-2B-Instruct-Q4_K_M.gguf (SHA-256 089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae). Both runs used text only.

From the repository root, start the model in another terminal and pass the two executable paths to the harness. The recorded runs used the optional --no-sandbox switch inside a disposable isolated environment with local fixtures.

```sh
llama-server -m Qwen3VL-2B-Instruct-Q4_K_M.gguf --host 127.0.0.1 --port 18755 -t 4 -np 1 -c 8192 --no-cache-prompt --cache-ram 0 --no-webui
python3 benchmarks/paired.py ./retina /path/to/agent-browser > benchmarks/repeat.jsonl
python3 benchmarks/paired.py ./retina /path/to/agent-browser --normalize > benchmarks/repeat-control.jsonl
python3 benchmarks/report.py repeat.jsonl
python3 benchmarks/report.py repeat-control.jsonl
```
