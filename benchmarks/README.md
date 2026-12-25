For Retina 0.4 and the incremental engine, see the [new three-step AI workflows and numbering regression tests](OBSERVATIONS.md).

# Retina 0.3 versus Retina 0.2 and agent-browser 0.45.1

**The biggest measured gain is in browser work on a narrow selector. The AI trials show a tradeoff.** All three tools ran the same 14 simulated workflows with a real local model. The new build retired unsafe references, which changed the numbers the model saw. It tied agent-browser on task outcomes, used 11 more tokens and took 2.6 seconds longer across all 14 attempts. One run per task cannot establish a small speed difference.

## Browser work without a model

Median milliseconds per warm CLI invocation. Each tool attached to its own Chromium. The fixture contained a single Save button under a unique `#panel`. Only the number of irrelevant siblings outside that panel changed. The harness checked every title and every snapshot's role and name. It randomized command and tool order, discarded a warm-up per cell and timed 11 calls per cell. Browser startup is excluded. [Harness](scoped.py) · [All samples](rerun-scoped.json)

| Siblings | Tool | Title | JSON title | Scoped snapshot |
|---:|---|---:|---:|---:|
| 0 | Retina 0.2 | 9.96 | 11.31 | 17.71 |
| 0 | Retina 0.3 | 8.98 | 6.82 | 17.55 |
| 0 | agent-browser 0.45.1 | 10.65 | 11.43 | 38.01 |
| 500 | Retina 0.2 | 10.14 | 12.37 | 114.10 |
| 500 | Retina 0.3 | 10.40 | 10.98 | 15.44 |
| 500 | agent-browser 0.45.1 | 9.14 | 10.71 | 116.89 |
| 2000 | Retina 0.2 | 7.92 | 9.41 | 348.91 |
| 2000 | Retina 0.3 | 10.61 | 11.22 | 20.41 |
| 2000 | agent-browser 0.45.1 | 9.01 | 11.00 | 278.52 |

With 2,000 unrelated siblings, median scoped capture fell from **348.91 to 20.41 ms** (17.1× as fast as the previous build, 13.6× as fast as agent-browser). With no unrelated siblings, Retina's median barely changed from 0.2. The title queries showed no consistent advantage across tools. The agent tasks below used unscoped snapshots on small pages, so they did not exercise this large-page improvement.

On the same 2,000-sibling fixture, the Blood allocation profiler measured **117 allocations and 16.8 KiB** in the new CLI versus approximately **4,200 allocations and 11.3 MiB** in the original audit. This counts cumulative allocations in the CLI process only. It excludes Chromium and the daemon. Profiles used `blood profile retina.main --release --alloc --runs 2 --warmup 1 -- snapshot -i -s '#panel'` after loading the fixture. [Original profile](alloc-previous.txt) · [Current profile](alloc-current.txt)

This measures a single matching subtree. Retina currently scopes to the first CSS match. Upstream can handle multiple matching roots and has different frame and modal behavior. See [the source comparison](../ARCHITECTURE.md). Differences here reflect algorithms, semantics and implementation choices. These tests cannot isolate the effect of the implementation language.

## Fourteen distinct model tasks

| Tool | Correct | Input | Output | Tokens | Wall s | Outside model s | Est. USD | Est. USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.2 | 9/14 | 2,832 | 195 | 3,027 | 166.968 | 3.325 | 0.009276 | 0.001031 |
| Retina 0.3 | 7/14 | 2,902 | 238 | 3,140 | 188.187 | 3.894 | 0.010455 | 0.001494 |
| agent-browser 0.45.1 | 7/14 | 2,902 | 227 | 3,129 | 185.562 | 6.077 | 0.010309 | 0.001473 |

Each row combines eight two-step decisions and six form plans. A success requires the correct page state, including the exact field values. The control below repeats eight tasks and is excluded from these totals. All failures count toward time, tokens and cost. **Actual API charges were $0**. Estimated USD uses $0.20/hour of hypothetical dedicated machine time, including inference. The cost per success is total estimated cost divided by the number of correct final states.

Retina 0.3 used 3.7% more tokens and took 12.7% longer than Retina 0.2 on these tasks. Its time outside model calls rose by 0.57 seconds from 0.2 and fell by 2.18 seconds (36%) versus agent-browser. Outside time includes CLI startup, browser work and harness overhead. Model calls took about 98% of Retina 0.3's total time. The native trials include different model-generated plans. Wall time is sensitive to those plans and to host load.

## Where the scores diverged

### Decisions with each tool's native refs

| Tool | Correct | Input | Output | Tokens | Wall s | Outside model s | Est. USD | Est. USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.2 | 5/8 | 1,622 | 64 | 1,686 | 79.125 | 1.894 | 0.004396 | 0.000879 |
| Retina 0.3 | 3/8 | 1,673 | 79 | 1,752 | 81.246 | 2.191 | 0.004514 | 0.001505 |
| agent-browser 0.45.1 | 3/8 | 1,673 | 79 | 1,752 | 84.030 | 3.125 | 0.004668 | 0.001556 |

[24 trials](rerun-native.jsonl). Each model call chose one control from a fresh snapshot. The model saw identical prompts for Retina 0.3 and agent-browser and made the same choices. On the invoice and scheduling tasks it chose incorrectly with both tools and correctly with 0.2. Old Retina reused short labels across snapshots, sometimes redirecting stale actions to a different button. Reintroducing that behavior would be unsafe.

### Control with identical short aliases

| Tool | Correct | Input | Output | Tokens | Wall s | Outside model s | Est. USD | Est. USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.2 | 5/8 | 1,622 | 64 | 1,686 | 76.973 | 2.016 | 0.004276 | 0.000855 |
| Retina 0.3 | 5/8 | 1,622 | 64 | 1,686 | 72.587 | 2.194 | 0.004033 | 0.000807 |
| agent-browser 0.45.1 | 5/8 | 1,622 | 64 | 1,686 | 73.597 | 3.228 | 0.004089 | 0.000818 |

[24 control trials](rerun-normalized.jsonl). All 16 model prompts and replies matched across the three tools. The harness displayed short labels from e1 on each snapshot and mapped the responses back to the actual IDs before dispatch. This restored the two lost decisions in this sample. It suggests testing revision-bound aliases in an agent adapter. It does not show a general advantage across models.

### Forms with one plan per task

| Tool | Correct | Input | Output | Tokens | Wall s | Outside model s | Est. USD | Est. USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.2 | 4/6 | 1,210 | 131 | 1,341 | 87.843 | 1.432 | 0.004880 | 0.001220 |
| Retina 0.3 | 4/6 | 1,229 | 159 | 1,388 | 106.940 | 1.703 | 0.005941 | 0.001485 |
| agent-browser 0.45.1 | 4/6 | 1,229 | 148 | 1,377 | 101.533 | 2.952 | 0.005641 | 0.001410 |

[18 trials](rerun-forms.jsonl). Every tool missed the name on the subscription form and published instead of saving a draft on the **local fixture**. No real transaction or publication occurred. In the Retina 0.3 refund trial, the generated plan submitted the correct refund and then tried to check an Exchange button. Retina refused the invalid action. Under a stricter metric requiring correct state **and** no command error, Retina 0.3 completed 3/6 forms and 6/14 distinct tasks, compared with 4/6 and 7/14 for agent-browser and 4/6 and 9/14 for Retina 0.2. The primary grade preserves the original harness rule.

## Reproduction

- Linux x86-64, four-CPU quota, Chromium 156.0.8078.79, Blood 0.0.22 release mode. All tools used native binaries, dedicated browser profiles, loopback CDP and identical fixtures. Each condition started with clean sessions and the same warm-up. Each task ran in shuffled tool order with all six permutations represented. Seed 91. Browser launch, warm-up and independent grading reads fall outside the timer.
- Qwen3VL-2B-Instruct-Q4_K_M.gguf in llama.cpp, text only, temperature zero, seed 451, no prompt cache, one slot, four threads, 8,192-token context. The server reported input and completion tokens. Decision limit 16 output tokens per step, form plan limit 96. [Model setup and previous trials](HISTORY.md). Compare results within this run because hardware throughput varies between runs.
- Previous Retina build [33a618d](https://github.com/isaacadams/retina/tree/33a618d), SHA-256 `4ff25352d3c9b81dd8e6bdd6b55a52cead5ab7dea1c130266c9c0816393d70ed`. AI and audit probes used the integrated 0.3 candidate `b69823050218a5628203c3605b5e1a6150ef78708e221fe0065d386ed36537cb`. The [subsequent build](https://github.com/isaacadams/retina/tree/1335d51) narrows effect declarations, updates package metadata and adds an explicit ping when starting a daemon. The scoped microbenchmark used this subsequent build, SHA-256 `e12263d107bf5e8270414bf76ac816f3a98664da3568e8b3cd651f05a954d453`. The native npm agent-browser executable was `02a8212b11c45807eea77cee4dd3cd394f5b7574106d3b7f9d289fc23b934603`.
- Earlier [audit probe](review-previous.json) and [updated probe](review-current.json) were run in sequence. Use the interleaved table above for latency comparisons. The [probe](review.py) exercises stale refs, readiness, invalid arguments, a delayed promise and JSON stdin.
- All work ran on synthetic, disposable local sites. No real credentials, external providers, long sessions, hosted browser charges or vision model costs were involved. The fixtures have been used in earlier iterations. These are small regression sets.

Run the local model as described in [the earlier report](HISTORY.md). From the repo root, supply paths to the previous and reference binaries. The isolated test runner added `--no-sandbox` to each browser harness. Keep the sandbox on in normal use.

```bash
args=(./retina /path/to/agent-browser --baseline /path/to/previous-retina)
python3 benchmarks/paired.py "${args[@]}" > benchmarks/rerun-native.jsonl
python3 benchmarks/paired.py "${args[@]}" --normalize > benchmarks/rerun-normalized.jsonl
python3 benchmarks/forms.py "${args[@]}" > benchmarks/rerun-forms.jsonl
python3 benchmarks/scoped.py "${args[@]}" > benchmarks/rerun-scoped.json
python3 benchmarks/compare.py
```
