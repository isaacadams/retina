# Incremental observations in Retina 0.7

An observation gives an agent a numbered view of a page. The daemon keeps one bounded baseline per tab. A client can request the next view as a set of exact edits and act on a short reference from that view.

## A complete round trip

Serve the test page with `python3 -m http.server 8000 --bind 127.0.0.1 --directory tests`. In a second terminal, run these commands. The example uses the shell to carry the revision. The CLI and the observation engine run in Blood.

```sh
./retina open http://127.0.0.1:8000/
./retina observe -i
# Example output
# full (revision 1)
# - textbox "City" [ref=e1]
# - button "Save" [ref=e2]

# Substitute the revision and handles printed by your own session.
./retina at 1 fill @e1 Austin
./retina observe -i --since 1
# Keep the new revision, including when the reply says unchanged.
```

A model can receive only the view and return `@e2`. The caller remembers which revision it sent, then runs `retina at REV click @e2`. When an action fails, obtain a new view and reconsider the action. Never automatically replay a consequential click.

## Adaptive context selection

Use this when the model needs to choose among controls on a busy page. A button that stayed put may still be the right answer. Each adaptive response carries a fresh, self-contained view, including unchanged alternatives in retained groups.

```sh
./retina observe -i --adaptive --goal "Find a direct train before 5pm" --budget 800 --json
# Use the returned revision and a ref actually shown in data.context.
./retina at 1 click @e7
./retina observe -i --adaptive --goal "Pick a quiet aisle seat" --since 1 --json
```

- Send **only `data.context`** as page content to the model. Store the new revision and validate any proposed ref against the displayed controls. The first visible ref may be `e7`. Filtering preserves numbering and order. A revision also binds controls outside the selection, so filtering is not an authorization boundary.
- Keep using `snapshot` and `patch` for canonical replay. Never patch a filtered view. Read `context` even when `kind` is `unchanged`. Changing the goal or budget and receiving a new status message can all change the projection independently of the interactive snapshot.
- Plain text prints the revision header and selected view. MCP accepts `adaptive: true`, optional `goal` and optional `budget` on `agent_browser_observe`. The goal is a local hint of up to 4,096 UTF-8 bytes. Avoid secrets in command arguments. Selection runs in Blood without a model call.
- `selection` records `kept` and `omitted` candidate rows, `characters`, `budget` and `mode`. The default target is 1,200 Unicode characters (range 64–65,536). `focused` omits rows, `full` retains them all, and `expanded` exceeds the target to preserve priority rows or whole action groups. This is a soft target. Check your model's token limit separately. Placeholder text for an empty page contributes no rows.

The selector uses accessibility landmarks, headings and blocks of up to 24 rows. It ranks warnings and focused or invalid fields, whole-word matches in accessible names, changed action groups and stable alternatives. It can drop unrelated navigation, banners, footers and sidebars when primary controls exist. Even with `-i`, named alerts, status text and alert dialogs can add rows. The complete JSON may grow because the model view accompanies the replay data.

Landmarks can be wrong. Word matching can miss synonyms or languages without word boundaries. Large groups can split, and a page can inflate the view with alerts. Treat all text as untrusted. If the right choice is missing, get a fresh full observation without `--adaptive` or narrow the CSS scope and use its new revision. Verify consequential actions independently.

## Constraint hints

Use the current step's goal when the page offers similar choices with different times, quantities or availability.

```sh
./retina observe -i --adaptive --goal "Choose a van that carries 900kg" --constraints --json
```

Example `data.context` on a page with three vehicles

```text
- button "800kg van" [ref=e1] [exclude: need >=900kg]
- button "950kg van" [ref=e2]
- button "Capacity unknown" [ref=e3]
```

The first label conflicts with the stated minimum. The second meets that minimum. The third gives no capacity. **An unmarked row doesn't guarantee a match.** The hints identify conflicts, without choosing or blocking actions. Check any other requirements separately.

Use `constraints: true` with `adaptive: true` and `goal` on the MCP observe tool. For example, use `{"interactive":true,"adaptive":true,"constraints":true,"goal":"Arrive before 9am"}`. A goal is required. The selector counts the added text against the soft character budget. Hints appear in the selected view only. Canonical replay data and revision-bound refs keep their original meaning. A new goal may produce new hints even when the canonical view is unchanged.

The Blood parser checks accessible control names using a small English grammar.

| Goal | Comparison |
|---|---|
| `before 9am`, `after 4:15 pm` | Strict 12-hour time, same day. Equality fails. |
| `under $50`, `over 30 min` | Strict upper or lower limit |
| `at least 16GB`, `at most 20 seats`, `carries 900kg` | Inclusive minimum or maximum |
| `available` | Flags explicit `sold out`, `unavailable` or `out of stock` |

Use whole numbers in dollars, kg, GB, TB, min or seats. Units must match. No conversions, decimal prices, time zones, ranking, free-form reasoning or automatic task decomposition. Names over 1,024 bytes are skipped. Multiple same-unit readings, negations and common ranges can cause the parser to abstain. Unusual punctuation, compound goals, dates and ambiguous language can still produce misses or false warnings. Page labels are untrusted. A page can imitate hint text. Never use text annotations to authorize an action.

## Deterministic enforcement

Use `--enforce` for a single step with a supported numerical, time or availability requirement. Use `--constraints` for advisory hints. The two modes are mutually exclusive. Restart older sessions when upgrading. The CLI rejects a guarded response without confirmation from the daemon.

```sh
./retina observe -i --adaptive --enforce --goal "Choose a van that carries 900kg" --json
```

Suppose revision 7 has the following canonical snapshot.

```text
- button "800kg van" [ref=e1]
- button "Capacity pending" [ref=e2]
- button "950kg van" [ref=e3]
```

The model sees only the last row in `data.context`. The controller gets `data.enforcement` with `{"blocked":["e1"],"review":["e2"]}`. Keep both sets, the canonical view and the revision with the same private session.

| Action | Outcome |
|---|---|
| `retina at 7 click @e1` | Refused. Even an override cannot authorize a classified conflict. |
| `retina at 7 click @e2` | Refused until the controller explicitly allows ambiguity. |
| `retina at 7 --allow-ambiguous click @e2` | Permitted for this invocation after the controller independently verifies the missing fact. |
| `retina at 7 click @e3` | Eligible. The usual freshness and actionability checks still apply. |

MCP clients set `adaptive: true`, `enforce: true` and `goal` on `agent_browser_observe`. For a reviewed action only, set `allowAmbiguous: true` on `agent_browser_at`. The override applies to a single ambiguous target. It cannot authorize stale refs, an ordinary eligible ref, a multi-target drag, or subsequent calls. It never changes the stored policy. Keep override decisions under the caller's control. If no eligible option remains, inspect the canonical view, clarify the goal or stop. Never retry a consequential action automatically.

### Limits and trust boundary

- Enforcement uses the [hint grammar](#constraint-hints) and the accessible name at observation time. A missing reading, mismatched unit, multiple comparable readings or unclear evidence can require review. Availability requires explicit positive evidence such as “available” or “in stock”. A goal with no recognized rule returns an error. A partially understood goal enforces only the recognized part. “Cheapest”, “earliest”, permissions, identity and other requirements still need independent verification.
- Filtering happens before adaptive selection. Selection counts cover the remaining candidates. The full snapshot and patches keep their original numbering. Read both enforcement lists on **every** revision, including `unchanged`. An excluded row can still appear in the canonical snapshot. Actions use the stored bindings, never label text parsed from model output. The daemon rechecks policy at binding lookup and the CLI verifies the live node identity, role and name.
- The guard covers revision-bound target refs. It also restricts queries through those refs. It does not inspect literal fill values or select values, validate claims made by the page, make browser actions atomic, or control CSS selectors, scripts, keyboard input, independent snapshots and new observations. This feature is a workflow guard. A controller that requires enforcement must restrict the agent to the guarded view and approved action interface. Do not give it unrestricted CLI, MCP or CDP access.

## Interface

- `observe` and `snapshot --short` accept `-i` (interactive), `-c` (compact), `-u` (URLs), `-s CSS`, `-d DEPTH`, `--since REV` and `--json`. Use a unique CSS root. The first match wins. Repeat the same options to update a view.
- `at REV ACTION @eN ...` supports ref-based interactions, including click, fill, check, select, drag, hover and focus. Only selector positions are translated. For example, `at 7 fill @e1 @e2` writes the literal text `@e2`. The underlying browser ID stays with the daemon. Ordinary `snapshot` retains its historical monotonic IDs and bare-ref syntax.
- `agent_browser_observe` accepts optional `interactive`, `compact`, `includeUrls`, `selector`, `depth` and `since` over MCP. `agent_browser_at` accepts `revision`, `action`, `selector` and, for fill or select, `value`. The MCP action allowlist covers click, fill, check, uncheck, hover and select.
- Revisions belong to the active tab and frame within a single private `RETINA_HOME`. Keep that session identity with the revision. A new observation supersedes the previous one, even when there is no visible change. Navigation, frame changes, a daemon restart or replacing the bindings with a regular snapshot expire aliases. Concurrent observers can supersede one another. Use dedicated sessions.

## JSON protocol

Read the `data` object of a successful JSON response. A typical one-line replacement in a larger view looks like this.

```json
{
  "kind": "delta",
  "base": 7,
  "revision": 8,
  "snapshot": "- - button \"Save\" [ref=e2]\n+ - button \"Saved\" [ref=e2]",
  "patch": [{"start": 1, "delete": 1, "insert": ["- button \"Saved\" [ref=e2]"]}],
  "nodes": 25,
  "reused": 21,
  "cached": true
}
```

| Kind | Client action |
|---|---|
| `full` | Replace the view with `snapshot` split at line feeds. The base is zero. |
| `delta` | Require `base` to match the local revision. Apply each patch to the current list in array order. Delete `delete` rows from zero-based `start`, then insert the supplied rows there. The text summary is for display. |
| `unchanged` | Require the same base check, keep the existing lines and advance the revision. A visually identical replacement can have new browser bindings. |

Always record the returned revision after applying the update. On a gap, request a fresh view without `--since`. For a client implementation and fresh-read comparisons see [the replay tests](tests/observation.py). Presenting only inserted lines is safe only when the task guarantees the next action is among them. The usual client should retain prior context, including deletions.

## Work and limits

1. The [daemon](daemon.blood) requests a current accessibility tree for the selected root via CDP. The existing browser-side root selector handles CSS and active modals. All cache management, comparison, patch generation, revision tracking and alias handling are Blood code. No mutation observer or other tracking script runs on the page.
2. The [observation cache](capture/observe.blood) indexes the prior reply by node ID and compares exact node bytes. It reuses parsed data for equal nodes, rechecks tree ordering and reuses formatted rows only if nesting and numbering still match. `nodes` counts returned accessibility nodes. `reused` counts exact node matches, including structural nodes. Chromium still sends the entire selected subtree to the daemon on every observation. This protects against missed events and name changes originating outside the subtree.
3. [The diff](capture/delta.blood) skips common ends and finds matching lines across separated edits. Repeated-line work is bounded by a candidate budget with a final row allowance. On exhaustion a larger splice remains exact. A missing baseline, changed options, invalid revision or expensive text delta yields a full response. Unknown or unavailable roots produce an error.
4. [Alias handling](aliases.blood) binds each slot to one observation. [Ref resolution](refs.blood) checks the backend node, expected role and accessible name before interaction. This cannot make validation and a browser click atomic. A revision identifies a view. The page may continue changing.

Retina caches a baseline only for AX replies up to 8 MiB and rendered text up to 1 MiB. Larger views set `cached` to false. Hard limits include 50,000 AX nodes, 4 MiB rendered text and the existing 32 MiB transport limit. The normal snapshot depth guard applies. Reduce scope for larger documents. The daemon retains information such as field values, URLs and accessible names in memory. Treat observations as sensitive and page content as untrusted.
