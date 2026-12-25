# Retina 0.2.0 engineering review

Reviewed [440eb7a](https://github.com/isaacadams/retina/tree/440eb7abb2857f5189fd3b3e554270af29c34ebf) on Linux x86-64 with Blood 0.0.22 and Chromium 156.0.8078.79. [Compatibility gaps](PARITY.md) describe missing capabilities. This review covers behavior already shipped, with [repeatable probes](benchmarks/review.py) and [raw measurements](benchmarks/review.json). The findings remain open.

**Release recommendation.** Keep the preview limited to disposable, non-sensitive sessions. Prioritize action identity, lost input and misleading success responses before claiming drop-in compatibility. A successful process exit alone cannot prove that the requested browser action happened.

## Reproduced behavior

| Priority | Observation and consequence | Code and acceptance test |
|---|---|---|
| High | A snapshot assigned Save to `@e1`. After inserting Cancel before Save and taking a new snapshot, clicking the earlier `@e1` clicked Cancel and returned success. Existing instructions tell callers to discard old refs, but stale plans still look valid. | [Numbering and installation](capture.blood#L137), [lookup](actions.blood#L11). Bind references to document, frame and stable browser node identity. Reject a retired ID before dispatching input. Repeat the two snapshots and assert that Cancel never receives the old click. |
| High | Plain `eval --stdin` returned 42 for `40+2`. With `--json` it reported success and the string `undefined`. A script can silently do nothing. | [Subprocess wrapper](batch.blood#L133), [stdin reader](actions.blood#L175). Pass bounded input through the wrapper or share an in-process dispatcher. Check equivalent values for ordinary, JSON and multiline Unicode input. Specify how a batch item requesting stdin is handled. |
| High | An asynchronous condition resolving true after 300 ms passed a 50 ms `wait --fn` in 307 ms. The success check precedes the deadline check. A hung condition can also occupy the single tab connection. | [Wait loop](actions.blood#L111), [transport deadline](daemon.blood#L237). Propagate remaining time through evaluation and transport. Require failure for late results, ensure the next command works and distinguish timeout from an evaluation error. |
| Medium | `open about:blank --wait-until typo`, `session typo` and `tab list typo` all exited zero. A caller cannot tell which instruction was ignored. Navigation only special-cases `domcontentloaded`. | [Navigation](navigation.blood#L14), [CLI](main.blood#L246). Reject invalid arguments before launching or navigating. Test accepted and rejected forms from the pinned CLI help, including an unchanged current URL on rejection. |
| Medium | The first integration run passed the navigation assertions, then temporary-directory cleanup failed with `Errno 39` in `profile-default/Default`. An unchanged rerun passed all 12 suites. The failure is consistent with asynchronous shutdown. The same failure recurred during review-script cleanup after the profile lock disappeared. The exact writer was not traced. | [Close](main.blood#L360) discards the CDP result, removes session metadata and exits without confirming browser termination. The original [test teardown](https://github.com/isaacadams/retina/blob/440eb7a/tests/navigation.py#L45) then deleted the profile. [CI reproduced this failure](https://github.com/isaacadams/retina/actions/runs/51719101038). The [test helper](tests/browser_exit.py) now waits up to five seconds for the managed browser to exit. [A second CI failure](https://github.com/isaacadams/retina/actions/runs/51719333712) occurred in outer profile cleanup after all 12 suites passed. Both test directories retry only nonempty-directory cleanup for up to five seconds. Retain ownership metadata on failure and wait for bounded shutdown. Stress repeated close and immediate relaunch. |

On a separate clean Chromium instance the native agent-browser 0.45.1 binary assigned Cancel to e2 and Save to e3 on the second snapshot. Its JSON stdin result was numeric 42 and it rejected the unknown open flag. This comparison covers only those probes. Reference reuse also affects model behavior in the [paired benchmark](benchmarks/README.md).

## Security and privacy review

These are defensive source-review findings. They describe data flows and missing controls. No unauthorized access or compromise was established.

| Priority | Boundary | Recommended change and verification |
|---|---|---|
| High | [Snapshot refs](capture.blood#L179) are stored on the page's window. [Actions](actions.blood#L12) trust that array and check connectivity. The page controls both the array and the DOM. | Keep the mapping in the daemon, resolve via CDP backend IDs, validate the frame and expected control again before acting, and return a stale-ref error when uncertain. Test ordinary re-render, tab switch and navigation. Require caller approval for consequential actions. |
| High | [State save](state.blood#L202) combines storage from one origin with all browser-context cookies in an unencrypted file. [Restore](state.blood#L235) checks the storage origin and sends the entire cookie array to CDP. Origin matching does not restrict cookie scope. | Separate explicit whole-context backup from origin-limited export. Validate cookie scope before applying any writes. Use two local test origins with inert values to check isolation. Keep the existing private-file checks and refusal to fall back to plaintext when an encryption key is supplied. |
| High | [Header settings](state.blood#L328) use target-wide CDP extra headers. There is no origin filter on this path. Sensitive custom values should not be assumed to remain on one site. | Document target scope, support origin-scoped settings and reject sensitive global configuration until that distinction is explicit. Verify redirect and subresource behavior with two test origins. |
| Medium | [Ordinary request logs](daemon.blood#L122) keep the raw URL, including query parameters. [Output](navigation.blood#L72) prints page-controlled log text directly. The separate [HAR export](har.blood#L3) deliberately omits several sensitive fields. | Share URL minimization with normal logs and escape terminal controls in human-readable output. Test with harmless markers. Keep raw diagnostic output explicit. |
| Medium | [Viewer](stream.blood#L33) displays a bearer URL, allows one viewer and checks its file once per frame. [Status](stream.blood#L66) reads a file without a live health check. [Session startup](daemon.blood#L36) also treats a failed ping as permission to remove a socket. | Keep loopback binding and random URLs. Distinguish busy, dead and disconnected endpoints. Verify disable, crash recovery and simultaneous clients. Avoid storing viewer links in shared logs. |

The [MCP allowlist](mcp.blood#L72), private directories and fresh output creation for downloads are useful safeguards. They do not isolate an agent from a browser profile's permissions. The integration harness used a disposable local browser with sandboxing disabled in an isolated runner. Keep Chromium sandboxing enabled in normal use.

## Performance

One warm-up per command followed by 11 timed calls in seeded, interleaved command order per page size. A single managed tab remained open. The fixture kept one Save button inside the selected panel and varied unrelated siblings. Times include CLI startup, IPC and Chromium. Sizes were run in increasing order. No model was involved.

| Unrelated divs | get title | JSON get title | snapshot -i -s '#panel' |
|---:|---:|---:|---:|
| 0 | 4.96 ms | 7.67 ms | 11.23 ms |
| 500 | 3.49 ms | 5.45 ms | 50.71 ms |
| 2,000 | 3.48 ms | 6.25 ms | 192.29 ms |

The scoped snapshot consistently returned the identical single line. The median increased **17.1×**. Two repeat runs measured 189 and 173 ms with 2,000 siblings, versus 11.6 and 11.2 ms with none. [collect_ax](capture.blood#L160) enumerates the document, requests the full accessibility tree and DOM snapshot, indexes them, renders a subtree, then checks all elements again. Use a browser-scoped subtree query and resolve only referenced nodes. Benchmark identical text, role, frame and stale-ref behavior before adopting a faster path.

JSON title retrieval added roughly 2–3 ms per call. [wrapped](batch.blood#L133) launches another process to recover text and [batch_data](batch.blood#L35) reconstructs JSON. A typed result shared by text, JSON, batch and MCP would also address the stdin defect.

Additional performance risks from inspection, without isolated timing measurements:

- [Event scheduling](daemon.blood#L297) drains available CDP messages before accepting a client. Limit work per turn and measure command latency during recording and heavy console activity.
- [Trace storage](daemon.blood#L142) checks a count once per batch, stores encoded event strings and [joins them](daemon.blood#L256) at stop. Large batches can overshoot the count. Bound bytes, expose truncation and stream to a private file instead of creating a single oversized IPC message.
- [State restore](state.blood#L250) performs a round trip per storage item and can stop after partial application. Return the completed item count on failure. Benchmark larger profiles before optimizing.

### Blood allocation profile

For the same 2,000-sibling fixture, `blood profile retina.main --release --alloc --runs 2 --warmup 1 -- snapshot -i -s '#panel'` reported about 4,200 allocations and 11.3 MiB of cumulative allocations in the CLI process. This excludes the daemon and Chromium. The largest runtime sites were receive-buffer growth (4.8 MiB), [AX node vector growth](capture.blood#L118) (2.9 MiB) and byte-to-string conversion (2.5 MiB). [Child ID vectors](capture.blood#L113) accounted for 4,015 allocations. Reducing the captured scope should come first. Then measure parsing from the received byte buffer, reserving the node count where available and using a single child-index vector with ranges. Check both latency and allocation counts. Hardware performance counters were unavailable.

## Blood idioms and organization

Checked against the bundled `blood guide style`, `blood guide perf` and `blood lint` for 0.0.22. The single package and explicit private helpers fit this application. Keep the narrow CDP boundaries, visible ownership transfers, structured errors and deferred file descriptor cleanup. The main maintenance problem is duplicated parsing and shared mutable state across responsibilities.

| Priority | Evidence | Suggested change |
|---|---|---|
| First | [CLI parsing](main.blood#L153) and [batch parsing](batch.blood#L73) independently interpret global flags. [MCP](mcp.blood#L76) maps typed inputs back into command tokens. | Define one typed request and result per operation. Parse flags once, preserve the literal operand boundary and let adapters format the result. Retain explicit MCP permissions. |
| First | [Session](main.blood#L85) represents ownership with a boolean and uses zero or empty fields for missing state. [Daemon](daemon.blood#L214) uses string prefixes, a fixed request offset and substring checks to recognize protocol replies. | Use enum variants for disconnected, attached and managed sessions. Parse CDP IDs, errors and event names from JSON fields. Test whitespace, reordered keys, late replies and payloads containing error-like text. |
| Next | [Interactions](actions.blood#L291) mixes flag parsing, target selection and input dispatch. [State](state.blood#L190) mixes browser storage, imports and local file management. [Capture](capture.blood#L160) combines tree construction, diffing and image capture. | Split by responsibility into internal folders such as `browser/`, `commands/`, `capture/` and `protocol/`. Keep `namespace retina` and one manifest unless a real capability or dependency boundary appears. Move one group per change and rerun the suite. |
| Next | The [parse references test](main.blood#L26) exercises a helper used only by that test. Production lookup uses [page-side logic](actions.blood#L11). Six Blood tests are embedded in production files. | Test the actual lookup path and move unit tests to `*_tests.blood` in a tests batch as recommended by the style guide. Keep separate browser tests for observable behavior. |
| Cleanup | Lint emitted **15 first-party advisories**. Twelve are unused service requirements across wrapped, next_packet, ready, wire, cdp, exchange and mcp. Two suggest Copy for ActPoint and ShotClip. One flags four consecutive strings in viewer. | Narrow unused effects first, starting at leaf functions. Review small value types for `@derive(Copy)`. Replace viewer positional strings with named fields. Expand multi-action one-liners when they hide early exits or cleanup. |

## How to verify

```sh
blood pkg fetch
blood check
blood test
blood build --release -o retina
blood lint
python3 tests/integration.py
python3 benchmarks/review.py > /tmp/retina-review.json
```

The release rebuild matched the installed binary byte for byte. All six Blood tests passed from cache. The full Chromium rerun passed after the cleanup failure described above. With the teardown helper, five consecutive navigation runs and the full integration suite passed locally. The review script records observed behavior and timings. It retries temporary-directory cleanup on a nonempty directory. The release code is unchanged. The test switch `TEST_NO_SANDBOX=1` was used only for local fixtures in this isolated runner. No external providers, real account data, hosted sessions, Windows, macOS or mobile targets were tested.
