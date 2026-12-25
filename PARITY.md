# Comparing Retina to agent-browser 0.45.1

The reference is the [0.45.1 CLI](https://www.npmjs.com/package/agent-browser/v/0.45.1), tested with its native Linux x64 GNU executable. The target includes options, JSON fields, error status, browser behavior, session lifecycle and external integrations. **Retina is a partial implementation.** A command in the middle column indicates an implemented workflow. It does not certify every flag or edge case.

| Area | Available in Retina | Outstanding examples |
|---|---|---|
| Sessions | Linux Chromium launch, loopback CDP port, named persistent profiles, connect, session list, close, init scripts, executable and browser args | Multi-session close, crash recovery, remote transports, hosted providers, non-Linux launch, other engines and mobile |
| Navigation | open/goto/navigate, reload, back/forward, read, pushstate | Exact readiness rules, Next.js routing, readable extraction and protocol variants |
| Accessibility | Chromium AX tree, interactive, compact, depth, scope, URL and delta snapshots, JSON refs | Shadow DOM, persistent ref identity, document restoration, full accessibility audits |
| Inputs | Click, double click, hover, check, tap, drag, focus, fill, type, press, keyboard, mouse, scroll, select, upload, download | Full keyboard layouts, human pointer paths, locator retries, all upload/download modes |
| Queries | get, is, find, wait and eval, including stdin | Exact selector engine, wait deadlines and network-idle semantics |
| Capture | PNG, JPEG, full page, annotated and scoped images, PDF, snapshot and image diffs, URL comparison | Recording, streaming, antialias handling, JPEG threshold, exact diff schema |
| Contexts | Tab selection, new tabs and windows, same-process frames, dialogs | Stable tab IDs, nested and cross-process frames, prompt timing |
| State | Cookies, local and session storage, current-origin state save/load/show, viewport, device presets, media, location, clipboard | Multi-origin restore, encrypted state, saved-state management, full device catalog, auth vault and credential providers |
| Network | Offline, headers, request log, mock/abort routes | HAR, authentication challenges, resource filters, complete glob and CORS semantics |
| Diagnostics | Console, errors, highlight, trace, CPU profiler, basic page timings | Full Web Vitals, React inspection, interactive DevTools |
| Agent use | Batch argv and stdin, JSON results, 31 MCP tools | Exact JSON and error schemas, MCP tool breadth, policy enforcement, confirmation, chat and dashboard |
| Ecosystem | Build from source | Installers, plugin and skill management, flows, WebMCP and Poppy |

## Verification

Run `python3 tests/integration.py` after a release build. The fixtures require Chromium, Python 3, Bash and `file`. The tests create disposable profiles and use loopback servers. The CI-only switch `TEST_NO_SANDBOX=1` is for isolated runners with trusted fixtures. Keep sandboxing enabled on personal machines.

- [Navigation](tests/navigation.py) exercises history, profile launch, tabs and diagnostic artifacts.
- [Interactions](tests/actions.sh) and [frames](tests/actions.frame.sh) check browser state, trusted event delivery, uploads and downloads.
- [Capture](tests/capture.sh) checks AX text, refs, deltas, images, thresholds, PDF and visual diffs.
- [Storage](tests/state.py), [batch](tests/batch.py) and [MCP](tests/mcp.py) check persistence, error paths and protocol messages.
- [Paired AI tasks](benchmarks/paired.py) compare an overlapping subset against the actual reference CLI. Other tests assert expected behavior on Retina only.
