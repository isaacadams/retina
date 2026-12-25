# Do constraint hints improve browser decisions?

Retina 0.6 flagged 10 conflicts on eight of the 24 decisions. The model completed **two of six workflows** with hints and **one of six** without them. Both runs got 19 individual decisions right. Adding hints cost 75 tokens across all six workflows (+3.0%). On this sample the improvement in completion comes from where the errors occurred.

| Configuration | Decisions | Completed | Input | Output | Tokens | Wall s | CLI s | Est. USD | USD / success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.6 with hints | 19/24 | 2/6 | 2,507 | 96 | 2,603 | 98.51 | 2.25 | 0.005473 | 0.002736 |
| Retina 0.5 adaptive | 19/24 | 1/6 | 2,432 | 96 | 2,528 | 97.71 | 2.30 | 0.005428 | 0.005428 |
| agent-browser 0.45.1 delta | 16/24 | 1/6 | 5,354 | 126 | 5,480 | 181.08 | 3.71 | 0.010060 | 0.010060 |
| agent-browser 0.45.1 scoped to main | 20/24 | 2/6 | 2,550 | 125 | 2,675 | 113.91 | 4.16 | 0.006328 | 0.003164 |

Retina with hints used 52.5% fewer tokens than upstream delta. Supplying the CSS selector `main` to agent-browser reduced that gap to 2.7%. Scoped agent-browser got the most individual decisions right and tied on completion. The sub-second difference between Retina runs is too small to draw a speed conclusion.

## What changed

The model changed two choices compared with 0.5.

- **Dispatch improved.** For the smallest van carrying 900 kg, Retina flagged the 800 kg vehicle. The model switched from the 1,000 kg van to the qualifying 950 kg van. Both of the model's choices satisfied the capacity threshold. Only the smaller one met the full request.
- **Workshop regressed.** For the latest online class before 4pm, Retina marked the 4pm option. The model changed from 3pm to 1pm. That workflow already had a mistake on its first step.

The model chose a flagged option twice. It chose 10am for a class after 10am and 9am for a flight before 9am. All ten flagged options were incorrect on these fixtures. Warnings alone did not prevent those clicks. Retina retains all displayed alternatives and applies no enforcement. See the [supported grammar and limitations](../OBSERVE.md#constraint-hints).

## Scope and reproduction

[Raw prompts, answers, timings and actions](constraints.jsonl) · [Harness](adaptive.py) · [Offline verification](check_adaptive.py)

This is a rerun of the [single-instruction experiment](ADAPTIVE.md#follow-up-experiment-with-one-instruction-per-turn). These six synthetic tasks informed development, so they are a regression check, not an independent validation set. Each step already has a separate instruction. The caller provides it, and planning costs are excluded. Only one small model and one trial per configuration were measured. Different refs, formatting and selection rules can affect comparisons between tools.

The model saw the goal clause, step, controls and output format. All four arms received identical instructions. The two Retina prompts differed only in the appended hints, verified offline. Dry runs checked that all choices were still available. The model then selected refs with no retries. Each workflow required four correct browser clicks in order, graded by the final page state. Each arm used a separate warm Chromium 156.0.8078.79 session, rotating order by task. Delta clients refreshed sparse patches as in the [adaptive comparison](ADAPTIVE.md). Wall time covers opening the fixture through the final click, including inference. Failed attempts count. Dollar estimates assume a $0.20/hour machine at elapsed wall time. No API charges were incurred.

Use Blood 0.0.22 release builds of [0.5](https://github.com/isaacadams/retina/commit/8f29308) and [0.6](https://github.com/isaacadams/retina/commit/648da00) and native agent-browser 0.45.1. Start the [local Qwen3-VL-2B Q4_K_M server](HISTORY.md) with four threads, one slot and prompt caching off. Generation uses temperature zero, seed 451 and at most 16 output tokens. Run from the project root. The disposable test runner used `--no-sandbox` for trusted local fixtures.

```bash
args=(./retina /path/to/agent-browser --v05 /path/to/retina-0.5 --split --arms constraints,adaptive,upstream-delta,upstream-main)
python3 benchmarks/adaptive.py "${args[@]}" --dry-run
python3 benchmarks/adaptive.py "${args[@]}" > benchmarks/constraints.jsonl
python3 benchmarks/adaptive.py --report benchmarks/constraints.jsonl
python3 benchmarks/check_adaptive.py
```
