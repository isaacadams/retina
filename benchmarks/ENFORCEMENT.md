# Does deterministic enforcement help a browser agent?

Retina 0.7 got **43 of 60 decisions right with 5,840 tokens**. It completed Orchestra and Bakery without an override. The other configurations completed none of the 12 five-step workflows. **Ten workflows still failed** with enforcement. The model often struggled to rank eligible alternatives.

| Configuration | Decisions | Completed | Input | Output | Total tokens | Wall s | CLI s | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Retina 0.7 enforcement | 43/60 | 2/12 | 5,600 | 240 | 5,840 | 333.08 | 7.74 | 0.018505 |
| Retina 0.6 advisory | 37/60 | 0/12 | 6,899 | 240 | 7,139 | 337.52 | 7.00 | 0.018751 |
| agent-browser 0.45.1 scoped to main | 38/60 | 0/12 | 6,687 | 343 | 7,030 | 404.22 | 12.30 | 0.022457 |
| agent-browser 0.45.1 delta | 34/60 | 0/12 | 13,927 | 343 | 14,270 | 640.52 | 12.10 | 0.035584 |

- Against the stronger scoped upstream control, enforcement used **16.9% fewer tokens** and 17.6% less elapsed time, with five more correct decisions. Against upstream delta the savings were 59.1% and 48.0%. Delta returned full views in all 60 observations. Every stage replaced all four task controls. This workload gives little evidence about pages with sparse updates.
- Against advisory Retina, enforcement used **18.2% fewer tokens** and changed a net six decisions for the better. It corrected 12 errors and lost six previously correct choices. The elapsed-time difference of 1.3% is small enough to treat as inconclusive. At the assumed hourly rate, cost per completed task was $0.009252 including failed attempts. The other runs had no completions, so their cost per success is undefined.
- On 44 guarded steps with eligible choices, the model got 30 right. Retina excluded 64 conflicting task options, none of which was the correct answer. Advisory Retina chose one of those options 12 times. Even after exclusion, satisfying a numeric bound did not guarantee a good ranking. On Ferry the model picked a 10:30am express sailing despite an 11:45am express also meeting the noon cutoff.
- On the two ambiguous steps, eight task options needed review. The model chose the right arrival on Rail and a plan priced at the exact exclusive cutoff on Data plan. Neither workflow completed. On the 14 unsupported steps the model got 12 right using ordinary adaptive context.

## Correct decisions out of five

| Workflow | Enforcement | Advisory | Scoped upstream | Upstream delta |
|---|---:|---:|---:|---:|
| Ferry | 3 | 3 | 3 | 3 |
| Backup | 4 | 2 | 4 | 3 |
| Orchestra | 5 | 2 | 2 | 3 |
| Grocery | 4 | 4 | 4 | 3 |
| Film crew | 4 | 3 | 4 | 3 |
| Museum | 3 | 4 | 2 | 2 |
| Coworking | 3 | 3 | 3 | 3 |
| Garden | 4 | 4 | 4 | 3 |
| Rail | 3 | 3 | 3 | 3 |
| Data plan | 3 | 3 | 3 | 3 |
| Bakery | 5 | 3 | 2 | 2 |
| Field survey | 2 | 3 | 4 | 3 |

## How the test works

[Raw trials](enforcement.jsonl) · [12 workflows and answer keys](enforcement_cases.py) · [Runner](enforcement.py) · [Offline checks](check_enforcement.py) · [Usage and limitations](../OBSERVE.md#deterministic-enforcement)

Each local Chromium page offers four new choices per step and six to twelve persistent navigation buttons. The goals combine ranking with strict time limits, inclusive prices, capacities, availability, recipient identity and permissions. Correct positions are balanced across all four slots. The browser records the actual clicked indexes in its title. Wrong clicks advance the page without revealing correctness. The model gets a fresh step instruction, step number, rendered page text and output format. It chooses a displayed reference. No retries, history, answer key or grader feedback. Scores require the entire five-click sequence to match. The tasks are scripted, independent decisions with real browser actions. They exclude planning cost and recovery.

- **Retina 0.7** requested enforcement every step. Only eligible controls appeared in the model context. On 14 unsupported instructions, the fixture runner explicitly requested an ordinary adaptive view after the CLI rejected the goal. Timing includes those calls. The CLI itself never silently downgrades enforcement.
- **Review policy** was fixed before inference. When no eligible control remained, the local test harness showed only reviewable rows from the canonical snapshot and issued a single `--allow-ambiguous` click for the model's choice. This happened on Rail's paired departure and arrival times and Data plan's monthly and setup fees. This simulated approval on disposable pages, with no human verification. A real controller should stop for independent verification. The no-review count treats these two workflows as stopped at that step. It is a counterfactual tally from the same traces.
- **Retina 0.6** supplied advisory hints on the same goals. **agent-browser** used native interactive delta mode and a separate control with a site-specific `-s main` selector. All arms kept native ref numbers. The model saw the selected page text only. Tool JSON and internal browser traffic are excluded from model tokens.
- Each tool had its own clean profile and warm session over loopback CDP. The runner rotated order so each configuration occupied each position three times. Wall time spans page open through final click, excluding startup, warm-up and scoring. CLI time includes subprocess and browser work. Costs price the whole machine at a hypothetical $0.20/hour, including failed attempts. No API fees. A small number of successes makes cost per success unstable.
- Linux x86-64, four-CPU quota, Chromium 156.0.8078.79, Blood 0.0.22 release builds of [0.6](https://github.com/isaacadams/retina/commit/0945547) and [0.7](https://github.com/isaacadams/retina/commit/ecd95c8), native agent-browser 0.45.1. Local Qwen3-VL-2B-Instruct Q4_K_M, text only, four threads, one slot, no prompt cache, temperature zero, seed 451, 16 generated tokens maximum.
- The fixtures were written to exercise supported rules and have clean main/navigation landmarks. Labels and page structure on live sites are less predictable. One small model and one run per workflow cannot establish general accuracy or speed. Filtering and action enforcement were tested together. The model benchmark measures the effects of the displayed choices. Separate [integration tests](../tests/enforcement.py) verify actual refusals and page side effects.

## Reproduce

Start the [local inference server](HISTORY.md). From the repository root, run the commands below. The isolated runner added `--no-sandbox` for these trusted loopback fixtures. Dry runs use the answer key to test reachability. They are excluded from scoring.

```bash
args=(./retina /path/to/retina-0.6 /path/to/agent-browser)
python3 benchmarks/enforcement.py "${args[@]}" --dry-run
python3 benchmarks/enforcement.py "${args[@]}" > benchmarks/enforcement.jsonl
python3 benchmarks/check_enforcement.py
```

The last command independently checks the committed prompts, displayed references, reported enforcement decisions, model selections, browser outcomes, token accounting and timing totals without a browser or model server.
