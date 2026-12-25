# Incremental observations and short references

On six three-step workflows, **Retina 0.4 with short refs and full context got the most tasks right (4/6)**. Sending only inserted controls on subsequent steps reduced the token count by 37% and time by 30%, but lost one correct outcome. For broad deployment, retain the full reconstructed view when unchanged controls or a consequential choice matter. Test a smaller context on the actual workload before adopting it.

## Three decisions per workflow

A local Qwen3-VL-2B model chose a button at each of three stages. The six goals required train and seat selection, invoice follow-up, a staged deployment, a laptop purchase, granting temporary access and restoring a backup. No accounts or external sites were used. Every configuration made all 18 model calls. There were no tool or parsing errors. Success required the page's recorded choices to match all three answers in order.

| Tool and view | Correct | Input | Output | Total tokens | Wall s | CLI calls s | Est. USD | USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.3 full | 3/6 | 4,160 | 91 | 4,251 | 136.62 | 2.09 | 0.007590 | 0.002530 |
| agent-browser 0.45.1 full | 3/6 | 4,160 | 91 | 4,251 | 141.49 | 3.33 | 0.007861 | 0.002620 |
| agent-browser 0.45.1 delta | 3/6 | 2,898 | 91 | 2,989 | 110.47 | 3.51 | 0.006137 | 0.002046 |
| Retina 0.4 full, short refs | **4/6** | 3,980 | 72 | 4,052 | 133.19 | 2.23 | 0.007400 | 0.001850 |
| Retina 0.4 incremental, short refs | 3/6 | 2,480 | 72 | **2,552** | **93.13** | 2.51 | **0.005174** | **0.001725** |

[All 30 trials, model prompts and outputs](workflows.jsonl) · [Fixtures, goals and scoring](workflows.py)

**Against the upstream delta mode**, Retina used 437 fewer tokens (14.6%) and 17.34 fewer seconds (15.7%) at the same overall score. They succeeded on different tasks. Against upstream full views it used 40.0% fewer tokens and took 34.2% less time. Relative to Retina's own full mode, incremental mode spent slightly longer in CLI calls. Almost all wall time was model inference.

| Task | 0.3 full | Upstream full | Upstream delta | 0.4 full | 0.4 incremental |
|---|---|---|---|---|---|
| Train | Pass | Pass | Pass | Pass | Pass |
| Invoice | Fail | Fail | Fail | Pass | Pass |
| Deploy | Pass | Pass | Pass | Pass | Pass |
| Order | Fail | Fail | Fail | Fail | Fail |
| Access | Pass | Pass | Pass | Pass | Fail |
| Recovery | Fail | Fail | Fail | Fail | Fail |

The invoice task exposed a numbering-sensitive choice. The old and upstream views led to an invoice for the wrong customer. Both 0.4 views yielded the correct choice. In the access workflow, the same model chose “Never” for expiry with Retina's incremental prompt and “7 days” with its full prompt. All five configurations missed the required shipping option and selected the wrong backup. An agent should verify policy-sensitive outcomes before submitting them.

### What changed in the model's input

The page kept five or sixteen persistent, clickable navigation controls and replaced three task buttons after each choice. A click on a distraction recorded an incorrect step. The model saw the same goal and step number each time, without prior conversation history. On full responses it received the entire interactive view. On a delta from either tool the harness sent the newly inserted rows. No answers, page-specific selectors or filtering by goal keywords were supplied to the model. These fixtures put the next valid action in the new panel by design. On an arbitrary website an unchanged control can be the right next action.

Retina emitted 12 deltas in 12 eligible updates. Upstream emitted six deltas and six full responses. Different fallback rules and label lengths both affect the comparison. Comparing the two Retina 0.4 modes holds the numbering scheme fixed. Tool JSON, patch metadata and revision values stayed in the harness. Token totals count exactly what went through the model API. Costs include time spent on incorrect attempts.

## Original numbering regression

The [original two-step tasks](paired.py) were rerun in the same environment after the six new workflows. Retina 0.4 used fresh `observe -i --json` views and bound clicks with `at REV click`. The other tools used their native interactive snapshots. The harness passed the real labels to the model in all three cases. No test-time relabeling was used.

| Tool | Correct | Input | Output | Tokens | Wall s | Outside model s | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.3 | 3/8 | 1,673 | 79 | 1,752 | 72.64 | 1.83 | 0.004036 |
| agent-browser 0.45.1 | 3/8 | 1,673 | 79 | 1,752 | 75.38 | 3.15 | 0.004188 |
| Retina 0.4 short refs | **5/8** | 1,622 | 64 | 1,686 | 66.74 | 2.02 | 0.003708 |

All 16 prompts and model replies for the new short refs exactly matched the [previous normalized control](rerun-normalized.jsonl). The regenerated short labels recovered the invoice and scheduling decisions while the browser tests rejected old revisions and replacement nodes. Plain `snapshot` retains long-lived IDs for compatibility. Use `observe` or `snapshot --short` to get the new behavior.

[24 trials](numbering.jsonl) · [Adapter](numbering.py) · [Regression tests](../tests/aliases.py)

## Update latency without inference

The [one-edit benchmark](updates.py) renames one button in a static page and verifies the updated label in every response. The same four warm browser sessions serve both sizes. A seeded shuffle changes command order each round. One warm-up and eleven timed calls per cell, median wall milliseconds including process startup, JSON conversion and client extraction. [Raw observations](updates.json)

| Buttons | Tool | Median ms | CLI JSON bytes | View bytes sent onward |
|---:|---|---:|---:|---:|
| 20 | agent-browser full | 31.90 | 1,745 | 544 |
| 20 | agent-browser delta | 30.12 | 680 | 31 |
| 20 | Retina full | 18.90 | 739 | 544 |
| 20 | Retina incremental | 21.10 | 281 | 31 |
| 200 | agent-browser full | 67.37 | 14,983 | 5,813 |
| 200 | agent-browser delta | 64.24 | 688 | 32 |
| 200 | Retina full | 61.15 | 6,521 | 5,784 |
| 200 | Retina incremental | 55.90 | 289 | 32 |

The daemon compared fresh accessibility node bytes and reused 600 nodes on the first timed 200-button update. This saves decoding, formatting and local transport work. Chromium still returns the selected accessibility subtree. CLI response size excludes the trailing newline and does not measure CDP traffic. Both delta modes supplied 32 bytes of changed text on the larger page.

## Method and reproduction

- Native release binaries, Linux x86-64, four-CPU quota, Chromium 156.0.8078.79, Blood 0.0.22, agent-browser 0.45.1. [Retina 0.4 implementation](https://github.com/isaacadams/retina/tree/6a5d685), SHA-256 `8e6cc461e218561ecfae4e96d48b96b346f78ab43c1ede021fd71286fee1b116`. [Retina 0.3](https://github.com/isaacadams/retina/tree/dc936dc), SHA-256 `e12263d107bf5e8270414bf76ac816f3a98664da3568e8b3cd651f05a954d453`.
- Separate clean profiles, dedicated browsers and sessions for all five configurations. Each CLI attached over the same loopback CDP path. Same warm-up. Tool order rotated through each position in the first five workflows and a seeded extra rotation in the sixth. Trial time covers page open through the final click, excluding warm-up, browser startup and the grader's title query.
- Same [llama.cpp and Qwen model setup](HISTORY.md) for all arms. Text only, four threads, one slot, no prompt cache, temperature zero, seed 451 and 16 generated tokens maximum per choice. No retries. Actual API charges were zero. Cost estimates use total wall time at a hypothetical dedicated machine price of $0.20/hour. This excludes training, provider bills and idle capacity.
- One run per task and tool, one model and synthetic browser content. A difference of one task changes the score by 16.7 percentage points. Timing noise, presentation and model choice can change these results. These runs cannot establish general superiority.

Start the model server following [the setup instructions](HISTORY.md). Run from the repository root. The isolated runner added `--no-sandbox` for trusted local fixtures only. Keep Chromium sandboxing enabled in normal use.

```bash
args=(./retina /path/to/agent-browser --baseline /path/to/retina-0.3)
python3 benchmarks/workflows.py "${args[@]}" --dry-run
python3 benchmarks/workflows.py "${args[@]}" > benchmarks/workflows.jsonl
python3 benchmarks/numbering.py "${args[@]}" > benchmarks/numbering.jsonl
python3 benchmarks/updates.py ./retina /path/to/agent-browser > benchmarks/updates.json
python3 benchmarks/check_observations.py
```
