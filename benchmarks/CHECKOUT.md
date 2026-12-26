# Can a browser agent verify a discount?

[Live demonstration](../docs/demo.mp4) · [Inputs and runner](checkout.py) · [All 104 measured runs](checkout.jsonl) · [Summary script](checkout_report.py)

## Repeat a known check

Open a fresh copy of the local checkout in a warm session, fill SAVE20, click Apply and read the total. The expected result is $80. The label route finds the input by label and the button by text. The snapshot route first asks for interactive controls and uses the returned references. Both tools ran the same CLI operations. Neither route calls an AI model.

| Method | Retina 0.7.0 (Blood) | agent-browser 0.45.1 (Rust) | Passed per tool |
|---|---:|---:|---:|
| Labels, median | 107.93 ms | 158.49 ms | 20/20 |
| Snapshot and refs, median | 142.69 ms | 245.61 ms | 20/20 |

On this machine the snapshot route took 41.9% less time with Retina. Measurements include process calls, navigation, snapshot where applicable, interaction and reading the total. They exclude browser startup, video recording, screenshots and the pauses used in the demonstration. This small local form has no third-party network traffic. A real checkout can be dominated by network or rendering time.

## Let a model decide

A separate agent test asks a local Qwen3-VL-2B-Instruct Q4_K_M model to pick the largest active discount from four buttons, one expired. Each tool supplies its native interactive snapshot. The harness accepts only a reference present in that snapshot, clicks it and reads the page title to grade the result. Each of 12 seeded pages appears once per tool.

| Tool | Correct | Input tokens | Output tokens | Total tokens | Total elapsed | Median | Estimated compute |
|---|---:|---:|---:|---:|---:|---:|---:|
| Retina | 12/12 | 1,137 | 60 | 1,197 | 41.615 s | 3.348 s | $0.00231 |
| agent-browser | 11/12 | 1,178 | 70 | 1,248 | 44.044 s | 3.578 s | $0.00245 |

The only miss was trial 4. The model chose 36% instead of 37% on agent-browser's snapshot. Both tools showed the correct option. Native references carried over from preceding workloads, so different digit lengths and tokenization affected the prompts. The model chose the reference and the CLI executed it. One miss on a dozen synthetic pages is weak evidence for an accuracy difference. No API was billed. Compute estimates multiply elapsed seconds by an illustrative $0.20 per hour divided by 3,600. See the [larger five-step evaluation](ENFORCEMENT.md) for failure cases.

## Reproduce

Run in benchmarks/ with Python 3, Chromium 156.0.8078.79 on PATH, the two binaries above and llama.cpp b13705. Use the text model alone. The original environment used four CPU threads and no GPU. Each CLI attaches to its own Chromium via CDP in a fresh temporary profile. The harness warms both tools, alternates first position and runs one trial at a time on a shared Linux host. Timings can vary. On this container the disposable local Chromium runners used the harness's --no-sandbox option. Prefer normal Chromium sandboxing where supported.

```sh
llama-server -m Qwen3VL-2B-Instruct-Q4_K_M.gguf -t 4 -c 4096 -np 1 --port 18755 --no-cache-prompt --no-warmup
# In another terminal
python3 checkout.py ../retina /path/to/agent-browser > local.jsonl
python3 checkout_report.py local.jsonl
```

An initial pilot incorrectly allowed only e1 through e4. The reported run was restarted with membership validation against each actual snapshot for both tools.
