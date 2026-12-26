# Retina

A browser CLI for agents written in Blood. Turn a page into a compact list of controls, act on a reference, and capture the result. Retina talks directly to Chromium over the Chrome DevTools Protocol (CDP).

[![Watch the Retina demo](docs/demo.gif)](https://raw.githubusercontent.com/isaacadams/retina/main/docs/demo.mp4)

[Watch with sound · 40 seconds · 1080p](https://raw.githubusercontent.com/isaacadams/retina/main/docs/demo.mp4) · [Made with Bloodshot](docs/bloodshot/) · [Transcript](docs/demo.vtt) · [Regression replay](benchmarks/REGRESSION.md) · [Checkout comparison](benchmarks/CHECKOUT.md) · [Agent evaluation](benchmarks/ENFORCEMENT.md)

Qwen uses Retina to reproduce a checkout bug, edits the pricing calculation and verifies the $80 total in Chromium. [Inspect the patch](benchmarks/repair/fix.diff) or [replay the saved test](benchmarks/REGRESSION.md#reproduce) with the model offline.

## Try it on Linux

Retina 0.7.0 is a **partial alternative to agent-browser**. [Compatibility matrix](PARITY.md) · [Engineering review and known issues](AUDIT.md). The CLI, CDP transport, background session process and MCP server are Blood. Chromium runs DOM expressions sent over CDP. No Node, Python, ChromeDriver or curl is required to operate the CLI. The tests and measurement harness use Python.

Build with Blood 0.0.22 and Clang 19. Install Chromium on your PATH or set `RETINA_EXECUTABLE_PATH` to your Chrome executable.

```sh
blood pkg fetch
blood check
blood test
blood build --release -o retina
```

Before upgrading, close running sessions with the previous binary. Earlier daemons have a different reference protocol.

Serve the checkout fixture in another terminal with `python3 -m http.server 8000 --bind 127.0.0.1 --directory tests`. Retina starts headless Chromium on the first command.

```sh
./retina open http://127.0.0.1:8000/
./retina snapshot -i
# Example only. Use the IDs from your own snapshot.
# - textbox "City" [ref=e1]
# - button "Save" [ref=e2]
./retina fill @e1 Austin
./retina click @e2
./retina get text
./retina screenshot receipt.png
./retina close
```

Use `--session NAME` for a separate profile, `--cdp PORT` to attach to a dedicated browser on loopback, or `--headed` on launch. For the original explicit-tab workflow, set `RETINA_PORT`, run `RETINA_SESSION=$(./retina start)` and export `RETINA_SESSION`. That environment variable pins a tab, so unset it for tab switching. Closing a managed session closes the browser. Closing an attached tab closes that tab.

[Architecture and opportunities for Blood](ARCHITECTURE.md) · [Enforcement benchmarks](benchmarks/ENFORCEMENT.md) · [Constraint benchmarks](benchmarks/CONSTRAINTS.md) · [Adaptive context benchmarks](benchmarks/ADAPTIVE.md) · [Retina 0.4 AI benchmarks](benchmarks/OBSERVATIONS.md) · [Earlier comparison](benchmarks/README.md)

## Adaptive context

Run `./retina observe -i --adaptive --goal "Choose the cheapest available ticket" --json`. Give the model `data.context` and keep `data.revision` for its action. Retina selects groups of related controls, preserves original refs and can omit unrelated navigation. Read the [selection rules and fallback guidance](OBSERVE.md#adaptive-context-selection) before using it for consequential actions.

Add `--constraints` with a single-step goal such as `"Arrive before 9am"` to flag explicit conflicts in the model view. A 9am arrival gets a warning and remains selectable. [Supported constraints and limitations](OBSERVE.md#constraint-hints)

For a supported single-step rule, use `./retina observe -i --adaptive --enforce --goal "Arrive before 9am" --json`. The model view excludes conflicts and uncertain options. The daemon blocks both on revision-bound actions. Only an ambiguous choice can be reviewed and allowed for one call. [Enforcement guide and trust boundary](OBSERVE.md#deterministic-enforcement)

## Incremental observations

For model-driven interactions use `./retina observe -i --json`. Send the model the snapshot, retain its revision and bind the returned choice to that revision with `./retina at REV click @e1`. On the next turn, `./retina observe -i --since REV --json` returns a full view, a replayable patch or an unchanged result. Update the revision in every case. The short refs start at e1 in each view. Older revisions fail closed.

[Observation protocol, examples and limitations](OBSERVE.md) · [Browser replay tests](tests/observation.py)

## Agent workflows

```sh
./retina --json snapshot -i
./retina batch --json "get title" "get url"
./retina diff snapshot
./retina network requests
./retina mcp
```

JSON and batch commands share the CLI dispatcher. Use `--json eval --stdin` for one UTF-8 script up to 4 MiB. Batch items cannot read stdin. Batch stdin is reserved for the command array. Network idle requires 500 ms without tracked HTTP(S) traffic since attachment. Existing requests from before attachment are invisible. Individual evaluations have a 16-second transport ceiling.

MCP uses newline-delimited JSON-RPC over stdio. Its tool allowlist excludes arbitrary eval and file transfers. The client inherits the session environment. See `./retina --help` for other commands.

## Capture and inspect

```sh
./retina network har start
./retina record start demo.webm --fps 12
./retina reload
./retina record stop
./retina network har stop page.har
./retina stream enable
./retina stream disable
```

Recordings use Chromium VP8 frames and a Blood WebM writer. Use a fresh output path and a fixed viewport. Recording stops at 64 MiB of frame payload, 18,000 frames or one hour. Stop recording before closing the tab. The read-only viewer accepts one client at a time on loopback. Keep the printed viewer URL private. It grants access to the visible screen.

HAR export captures up to 2,048 HTTP(S) requests on the selected tab. It omits query strings, fragments, URL credentials, cookie and authorization headers and request bodies. The optional `--content text` and `--content all` modes can expose sensitive responses. Even redacted archives can contain private paths.

`state save --name NAME` saves unencrypted state in a private directory. `state list`, `state show NAME`, `state rename OLD NEW`, `state clear NAME` and `state clean --older-than DAYS` manage those files. Use `state load --name NAME` from the matching origin. Retina saves one HTTP(S) origin's local and session storage and up to 256 supported host-only cookies for its root URL. Domain, partitioned, path-specific and incompatible cookies are omitted. The browser may share cookies across ports on one host. For stronger isolation use separate profiles. The standalone `cookies get` and `cookies clear` commands still cover the entire browser context.

State restore validates all entries before writing. It merges existing storage and reports how many writes Chromium confirmed if a step fails. Earlier writes can remain in place.

`set headers '{"X-Example":"demo"}'` replaces custom headers for the selected tab. Only requests sent to the current HTTP(S) origin receive them, including requests from other pages targeting that origin. Each redirect is checked separately. Use `set headers '{}'` to clear. Global overrides are unsupported. Avoid putting secrets in command arguments, which can appear in process listings and shell history.

## Privacy and limits

Use a disposable browser with trusted local users. Debugging ports can control the browser. The private directory `RETINA_HOME` defaults to `~/.retina` and stores session metadata and persistent profiles. Closing the browser leaves profile contents on disk. Treat saved state files, traces, screenshots and logs as sensitive. Capture paths can be overwritten.

The session process retains up to 1,000 entries per log and exits after 30 minutes idle. In-memory settings and logs disappear on detach. CDP messages are limited to 32 MiB. The daemon assigns refs from a separate range per target. Matching nodes can keep their refs across snapshots. Navigation, a changed role or name, a replacement node, a new daemon or a change of frame can invalidate a ref. Refresh after changes and never hard-code numbers. A page can still move or replace content while an action is in progress. Check the destination before acting on untrusted content. The demo above shows an earlier CLI version.


Ordinary request logs remove credentials, query strings and fragments and omit non-HTTP(S) URLs. Paths and console text can still contain secrets. Human-readable output replaces terminal controls except tabs and line breaks. Trace capture retains a prefix of at most 100,000 events or 16 MiB of encoded event data. Check `droppedEvents` in the exported JSON before analyzing a trace.
