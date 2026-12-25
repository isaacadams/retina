# Does adaptive context help a browser agent?

**Retina 0.5 made 16 of 24 correct decisions with 3,159 tokens.** Agent-browser made 12 with 6,111 tokens. The difference was smaller against Retina 0.4 incremental, where adaptive gained one correct decision while using 28.5% fewer tokens. **All five configurations failed every four-step workflow.** There is no evidence of better end-to-end completion on this test.

## Same complete goal on every turn

A local Qwen3-VL-2B model chose real browser refs from text on six synthetic pages. Each workflow required four decisions. Wrong choices advanced the page and remained in the score. A complete success required all four choices in order. Every configuration made all 24 calls.

| Configuration | Decisions | Workflows | Input | Output | Total tokens | Wall s | CLI s | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.5 adaptive | 16/24 | 0/6 | 3,063 | 96 | 3,159 | 125.65 | 2.75 | 0.006980 |
| Retina 0.4 incremental | 15/24 | 0/6 | 4,320 | 96 | 4,416 | 159.02 | 2.87 | 0.008834 |
| Retina 0.4 full | 13/24 | 0/6 | 5,691 | 96 | 5,787 | 206.96 | 3.03 | 0.011498 |
| agent-browser 0.45.1 delta | 12/24 | 0/6 | 5,985 | 126 | 6,111 | 214.45 | 4.55 | 0.011914 |
| agent-browser 0.45.1 full | 12/24 | 0/6 | 5,985 | 126 | 6,111 | 224.55 | 4.40 | 0.012475 |

[All 30 trials with prompts, outputs and timings](adaptive.jsonl) · [Harness and answer keys](adaptive.py) · [Independent accounting checks](check_adaptive.py)

The adaptive run used 48.3% fewer tokens and 41.4% less wall time than upstream delta. It got all 12 decisions upstream delta got right plus four others. Relative to Retina incremental it corrected two decisions and lost one. With zero successes, cost per successful workflow is undefined for every row. The dollar column prices elapsed time at a hypothetical $0.20 per hour for the entire machine. No model API was billed.

| Correct out of four | Adaptive | Incremental | Retina full | Upstream delta | Upstream full |
|---|---:|---:|---:|---:|---:|
| Workshop | 3 | 3 | 3 | 2 | 2 |
| Research | 3 | 3 | 3 | 2 | 2 |
| Parts | 2 | 2 | 2 | 2 | 2 |
| Dispatch | 3 | 3 | 1 | 2 | 2 |
| Venue | 3 | 2 | 2 | 2 | 2 |
| Travel | 2 | 2 | 2 | 2 | 2 |

For example, adaptive chose the nearest certified driver correctly, then chose the 800 kg van for a 900 kg load. All four vans appeared in the prompt. On the workshop page every configuration chose the class at 10am even though the request said after 10am. A smaller view alone cannot ensure correct constraint reasoning.

## What changed in the prompt

- Each page has four task buttons under `main` and 6–12 navigation buttons. Some steps replace only two buttons, and the right answer sometimes stays unchanged. These fixtures favor a selector that recognizes well-marked navigation. Every adaptive view retained all four task choices and dropped the navigation. This mainly tests landmark selection. It gives little evidence about ranking in unstructured pages, large forms, or tasks that depend on navigation.
- Both delta clients used inserted lines on an update, refreshing the full view for a patch with fewer than three selectable refs. These thresholds were set before inference. Browser time and bytes include discarded patches. Upstream returned 22 full views and two patches requiring refresh. Retina 0.4 used 12 patches, six initial views and six refreshes. In general a patch can still omit a needed control. We verified that all choices were present on every scored turn here.
- Retina 0.5 used `observe -i --adaptive --goal … --json` with the default 1,200-character target, then supplied `--since` on later steps. Only `data.context` reached the model. Canonical replay data remained available. Across 24 observations, JSON responses occupied 20,381 bytes versus 18,233 for Retina incremental. Model tokens and CLI bytes measure different things.
- Native refs were preserved. Retina uses revision-bound short refs. Upstream assigns its own numbers. The tools also format rows differently. The gap includes these differences. See the [numbering controls](OBSERVATIONS.md). The higher score cannot be attributed to the implementation language.

## Earlier three-step tasks

On a [fresh adaptive run](adaptive-legacy.jsonl) of the [previous six tasks](OBSERVATIONS.md), Retina got 14/18 decisions and 3/6 workflows with 1,730 input and 72 output tokens. Total time was 71.96 s, equivalent to $0.003998 or $0.001333 per success including failed attempts. The saved 0.4 incremental run also got 14/18 and 3/6 with 2,552 tokens. Adaptive saved 29.4%. The previous full view completed 4/6 using 4,052 tokens. Those baselines were recorded earlier, so avoid comparing their timings directly.

## What if you already know the page?

A [separate agent-browser control](adaptive-main.jsonl) used `snapshot -i -s main --json` on the same tasks. It got **14/24 decisions and 0/6 complete** with 3,181 input and 125 output tokens, 3,306 total. Wall time was 151.32 s including 4.19 s in the CLI, or $0.008407 at the same rate. Adaptive used only **4.4% fewer tokens** than this scoped control. On a known site, a simple selector gets most of the savings. Retina selected the same set of choices without site-specific configuration. This control ran separately, so timing is less comparable.

## Follow-up experiment with one instruction per turn

After seeing failures with compound instructions, we [repeated the six tasks](adaptive-split.jsonl) with only the current clause of the goal. The harness split instructions at sentence boundaries and “, then ”, using the step index and no answer key or page information. All three configurations received identical task instructions. The benchmark assumes a caller who already knows the current step. No planning cost is included. Retina does not automatically decompose goals.

| Configuration | Decisions | Workflows | Input | Output | Total tokens | Wall s | CLI s | Est. USD | USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina adaptive | 19/24 | 1/6 | 2,432 | 96 | 2,528 | 106.50 | 2.36 | 0.005916 | 0.005916 |
| agent-browser delta | 16/24 | 1/6 | 5,354 | 126 | 5,480 | 184.24 | 4.13 | 0.010235 | 0.010235 |
| agent-browser scoped to main | 20/24 | 2/6 | 2,550 | 125 | 2,675 | 120.35 | 4.28 | 0.006686 | 0.003343 |

**The scoped upstream control completed the most workflows and had the lowest estimated cost per success.** Adaptive used the fewest tokens. With one instruction per turn, Retina improved from 16 to 19 correct decisions and saved a further 20.0% of tokens. The four displayed task choices stayed the same. Shorter instructions helped both tools on these fixtures. This exploratory result needs replication with new tasks.

## Method and reproduction

Linux x86-64, four-CPU quota, Chromium 156.0.8078.79, Blood 0.0.22 release builds [0.4](https://github.com/isaacadams/retina/commit/97a68eb) and [0.5](https://github.com/isaacadams/retina/commit/e31a1fc), native agent-browser 0.45.1. Same [llama.cpp and Qwen3-VL-2B Q4_K_M setup](HISTORY.md) across trials, text only, one slot, four threads, temperature zero, seed 451, maximum 16 output tokens, no prompt caching. The model received only the goal, step number, rendered text and response format on each call. No history, retries or model-based grader. A script checked the page's recorded sequence of choices.

The runner warmed separate browser profiles and sessions over loopback CDP and rotated tool order by task within each comparison. Wall time runs from open through final click, excluding warm-up and the title query. CLI time is the sum of subprocess times within that window. Tokens come from server usage and include failed attempts. One run per task per configuration, one small model, six synthetic workflows. Decisions within workflows are correlated. Timing noise and small differences in prompts can change the ordering. These results do not establish general accuracy gains or performance on live sites.

From the project root, start the [local model server](HISTORY.md) and run the following. Add `--dry-run` to exercise each browser with known choices before scoring. The disposable test environment used `--no-sandbox` on trusted loopback fixtures only.

```bash
args=(./retina /path/to/agent-browser --baseline /path/to/retina-0.4)
python3 benchmarks/adaptive.py "${args[@]}" > benchmarks/adaptive.jsonl
python3 benchmarks/adaptive.py "${args[@]}" --legacy --arms adaptive > benchmarks/adaptive-legacy.jsonl
python3 benchmarks/adaptive.py "${args[@]}" --arms upstream-main > benchmarks/adaptive-main.jsonl
python3 benchmarks/adaptive.py "${args[@]}" --split --arms adaptive,upstream-delta,upstream-main > benchmarks/adaptive-split.jsonl
python3 benchmarks/check_adaptive.py
```

The last command also works offline on the committed traces. It checks the goal, step, available labels, displayed refs, chosen actions, page results, model identity and token accounting.
