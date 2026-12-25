# Comparing Retina to agent-browser 0.45.1

The reference is the [0.45.1 CLI](https://www.npmjs.com/package/agent-browser/v/0.45.1), tested with its native Linux x64 GNU executable. The target includes options, JSON fields, error status, browser behavior, session lifecycle and external integrations. **Retina is a partial implementation.** A command in the middle column indicates an implemented workflow. It does not certify every flag or edge case.

| Area | Available in Retina | Outstanding examples |
|---|---|---|
| Sessions | Linux Chromium launch, loopback CDP port, named persistent profiles, connect, session list, managed close --all, init scripts, executable and browser args | Full crash recovery, remote transports, hosted providers, non-Linux launch, other engines and mobile |
| Navigation | open/goto/navigate, reload, back/forward, read, pushstate | Exact readiness rules, Next.js routing, readable extraction and protocol variants |
| Accessibility | Chromium AX tree, interactive, compact, depth, scope, URL and delta snapshots, JSON refs, [revision-bound observations and adaptive context](OBSERVE.md) | Automatic upstream --observe attachment, browser-side dirty-region tracking, shadow DOM coverage, multi-match scopes, document restoration, full accessibility audits |
| Inputs | Click, double click, hover, check, tap, drag, focus, fill, type, press, keyboard, mouse, scroll, select, upload, download | Full keyboard layouts, human pointer paths, locator retries, all upload/download modes |
| Queries | get, is, find, wait and eval, including stdin | Exact selector engine, waits across navigation, tracking requests started before attachment |
| Capture | PNG, JPEG, full page, annotated and scoped images, PDF, snapshot and image diffs, URL comparison, native WebM, read-only WebSocket viewer | MP4, contact sheets, remote input, antialias handling, JPEG threshold, exact diff schema |
| Contexts | Tab selection, new tabs and windows, same-process frames, dialogs | Stable tab IDs, nested and cross-process frames, prompt timing |
| State | Cookies and current-origin import, local and session storage, named state save/load/show/list/rename/clear/clean, viewport, device presets, media, location, clipboard | Multi-origin restore, encrypted state, full device catalog, auth vault and credential providers |
| Network | Offline, headers, request log, mock/abort routes, HAR 1.2 export | Full header capture, authentication challenges, resource filters, complete glob and CORS semantics |
| Diagnostics | Console, errors, highlight, trace, CPU profiler, basic page timings | Full Web Vitals, React inspection, interactive DevTools |
| Agent use | Batch argv and stdin, JSON results, 33 MCP tools | Exact JSON and error schemas, MCP tool breadth, policy enforcement, confirmation, chat and multi-session dashboard |
| Ecosystem | Build from source | Installers, plugin and skill management, flows, WebMCP and Poppy |

## Work to prioritize

1. **Broaden safety controls.** The [audit follow-up](AUDIT.md) covers daemon refs, JSON stdin, deadlines and origin isolation. User approval for consequential actions, domain policy and content boundaries remain host responsibilities.
2. **Extend lifecycle coverage.** Exercise browser crashes during writes, recovery when an externally closed tab disappears and reattachment under concurrent load. State restore reports partial writes and does not roll them back.
3. **Verify the client contract.** Run the same fixtures through both CLIs. Compare status, structured result types, errors, selected tab, resulting DOM and output files. Include unknown flags, literal operands, disabled controls, redirects, multiple frames and stale refs. The current AI runs exercise only a small subset.
4. **Extend coverage by environment.** Certify each additional engine, operating system and provider separately. Record unavailable platforms as unverified. A Linux Chromium pass cannot establish mobile, hosted or cross-browser compatibility.

## Differences that affect migration

| Upstream behavior or option | Retina 0.6.0 |
|---|---|
| `open` without a URL | Opens about:blank. |
| Stable references across session snapshots | Daemon-backed backend node IDs, scoped to the current target and frame. A scoped snapshot currently selects the first matching root. |
| `--json eval --stdin` | Reads bounded stdin directly. Batch items reject `--stdin`. |
| Session names with underscores or Unicode letters | ASCII letters, digits and hyphens only, up to 128 bytes. |
| `--restore`, restore checks and autosave policy | Explicit named state files and persistent local profiles only. |
| `--allowed-domains`, action policy, `confirm`, `deny`, `--content-boundaries`, `--max-output` | No equivalent enforced policy. Enforce restrictions in the host before granting browser access. |
| `--auto-connect`, remote CDP or WebDriver endpoints | Loopback HTTP port only. Auto-connect defaults to 9222 without discovery. |
| `dashboard` and bidirectional streaming | One read-only viewer on loopback. No dashboard session manager or remote input. |
| `install`, `upgrade`, `doctor`, `profiles` | No equivalent setup commands. Supply a Chromium executable. |
| `a11y`, `react`, `auth`, `chat`, `plugin`, `skills`, `flow`, `webmcp`, `poppy` | Missing as command families. AX snapshots and MCP stdio do not cover these protocols. |

This is a prioritized inventory based on the pinned CLI help, code inspection and selected live comparisons. It is not an exhaustive flag-by-flag conformance result.

## Verification

Run `python3 tests/integration.py` after a release build. The fixtures require Chromium, Python 3, Bash and `file`. The tests create disposable profiles and use loopback servers. The CI-only switch `TEST_NO_SANDBOX=1` is for isolated runners with trusted fixtures. Keep sandboxing enabled on personal machines.

- [Lifecycle](tests/lifecycle.py), [protocol](tests/protocol.py), [refs](tests/refs.py), [waits](tests/actions.wait.py) and [origin isolation](tests/isolation.py) cover the audit regressions.
- [Navigation](tests/navigation.py) exercises history, profile launch, tabs and diagnostic artifacts.
- [Interactions](tests/actions.sh) and [frames](tests/actions.frame.sh) check browser state, trusted event delivery, uploads and downloads.
- [Capture](tests/capture.sh) checks AX text, refs, deltas, images, thresholds, PDF and visual diffs.
- [Storage](tests/state.py), [batch](tests/batch.py) and [MCP](tests/mcp.py) check persistence, error paths and protocol messages.
- [Recording](tests/record.sh), [HAR](tests/har.py), [streaming](tests/stream.py) and [saved state](tests/state_files.py) verify playback, export, WebSocket frames and concurrent access.
- [Paired AI tasks](benchmarks/paired.py) compare an overlapping subset against the actual reference CLI. Other tests assert expected behavior on Retina only.
