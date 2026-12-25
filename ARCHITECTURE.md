# Where Blood could make browser agents faster

Source audit of [agent-browser 0.45.1][upstream], commit `d0f06133e8e30f699c6ac7d435e4dd04c899beea`. This is the version used in Retina’s trials. Code paths below describe that version. Proposed improvements need measurement. They are separate from shipped features.

**Build a Blood library that turns a changing page into a small, verifiable update for the agent.** The first useful product would answer “What changed after my last action, what can I do now, and did the action work?” A second project could specialize in repeated tasks where a successful plan can be safely reused. Both attack the number of model tokens or turns. Replacing Rust’s JSON parser alone can only save time spent parsing.

## Implementation update

Retina 0.5 layers [adaptive context selection](OBSERVE.md#adaptive-context-selection) over the revision-bound observation engine. During AX traversal, [snapshot.blood](capture/snapshot.blood) records each candidate row's landmark, action state and whether its rendering could be reused. [adaptive.blood](capture/adaptive.blood) groups rows, ranks those groups and emits retained rows in their original order. The model sees a fresh view even when the client receives a patch. Chromium still computes the accessibility tree on each observation. Savings depend on sending only the selected text to the model.

## What actually runs

```text
Agent or script
  ├─ shell → native Rust CLI
  ├─ MCP client → stdio server → CLI subprocess for browser tools
  └─ optional dashboard / chat → local streaming server
                  │
        session daemon (Rust, Tokio)
          ├─ Chrome DevTools Protocol (CDP) → Chromium / alternate engine
          ├─ WebDriver BiDi → Firefox
          └─ WebDriver → Appium / Mobile Safari
```

The diagram shows browser-backed operations. There are shortcuts. An explicit URL passed to `read` can use HTTP without starting Chrome. Saved flows can replay first-party HTTP requests. The caller usually supplies the AI model. A normal `click` does not pay for an LLM inside agent-browser.

1. **Installation and launch.** The [npm manifest][package] distributes optional native packages by OS, architecture and Linux libc. The [Node launcher][launcher] locates the binary and tries to redirect later invocations to it. The [upstream benchmark notes][bench] say releases since 0.23.0 ship only the Rust daemon. Retina’s tests invoke the Linux GNU binary directly. Charging the competitor for `npx` or installation on every step would distort the result.
2. **Command to daemon.** The [entry point][main], argument parser, [connection layer][connection] and [daemon][daemon] handle launch, session selection, admission and newline-delimited JSON. Unix uses a domain socket. Windows uses loopback TCP. The daemon holds session state across calls and takes a mutex during command execution. A long operation can therefore delay another client on that session. Independent sessions have independent daemons.
3. **Daemon to browser.** The [dispatcher][actions] runs policy checks and invokes action-specific modules. The [CDP client][cdp] multiplexes WebSocket commands, correlates response IDs with pending requests and broadcasts events. Chrome for Testing is the default [download][install]. Attaching to an existing browser avoids that launch. Chrome supplies the network stack for page loads, Blink layout and accessibility semantics, V8 JavaScript, input dispatch and rendered pixels. Normal Chromium commands go directly through CDP. Playwright, Puppeteer, Selenium and ChromeDriver are alternatives in this space, outside the normal Chromium command path.
4. **Browser to model.** [Snapshots][snap] convert the browser’s accessibility tree into roles, names, states and refs. A ref is a short handle for an element. The corresponding [input code][click] resolves the intended element and checks whether it is actionable. [Hit testing][hit] handles viewport position and covering elements. The browser receives input events. No compiler optimization can remove a real page’s required server response or make an obstructed control safe to click.
5. **Receipts.** A command returning zero says less than the page state. A task grader can verify the saved field values, selected appointment or updated record. Our [form harness](benchmarks/forms.py) grades the page, including cases where the model picked the wrong submit button.

## Dependencies and adjacent tools

The [Rust manifest][cargo] lists direct dependencies. The [lockfile][lock] pins the transitive graph. Packages compiled into the executable, separately installed programs, browser protocols and optional services have different costs.

| Layer | Components and responsibility | When it matters |
|---|---|---|
| Runtime and IPC | Tokio, futures-util, async-trait, socket2, libc or windows-sys, serde, serde_json, base64 | Repeated commands, in-flight CDP events, large trees and image payloads |
| HTTP and WebSockets | reqwest, tokio-tungstenite, rustls, certificate loaders, webpki-roots, url, psl, encoding_rs | CDP, direct HTTP reads, provider APIs, remote sessions, browser downloads. Ordinary page fetches remain inside the browser. |
| Identity and persistence | [Auth profiles][auth], [state][state], AES-GCM, random generation, UUIDs, SHA-2 and HMAC support | Optional credentials, saved state and signed integrations. Retain established security libraries. |
| Visuals | [Screenshot pipeline][shots], image crate, [text and pixel comparison][diff], similar, [recording][record], external FFmpeg | Image encoding, comparison, cursor compositing, contact sheets and video. Plain text snapshots need no FFmpeg. |
| Page analysis | [Embedded axe-core][a11y], injected JS, [React tooling][react] | Accessibility audits and framework inspection. A regular AX snapshot does not run a full axe audit. |
| UI and optional AI | [Next.js and React dashboard][dashboard], AI SDK, [embedded static build][build], [gateway chat][chat] | Source builds and dashboard users. The regular shell loop requires no running Next.js server. |
| Agent interfaces | [MCP server][mcp], [skills][skills], [Eve extension][eve], [sandbox helpers][sandbox], [plugins][plugins] | Tool discovery, integration and tool definitions in the model’s context. These can cost tokens even if a particular action is cheap. |
| Page-provided actions | Experimental [WebMCP][webmcp] lets a page offer structured tools. [Personal Agent Protocol][poppy] handles a distinct consent-based session join. | Participating sites only. Verify tool origin, arguments and authorization before consequential operations. |
| Browser alternatives | [Firefox][firefox] uses WebDriver BiDi and a composed DOM walk. [Lightpanda][lightpanda] is a Zig headless engine. Experimental [Obscura][obscura] uses Rust and V8. Both expose CDP. [Mobile Safari][ios] uses Xcode, Appium and XCUITest. | Different compatibility, rendering and startup characteristics. Test separately. A CDP endpoint does not imply Chrome-equivalent behavior. |
| Remote backends | [Provider adapters][providers] support services including Browserbase, Browserless, Browser Use, Kernel and Amazon Bedrock AgentCore Browser. | Startup, regional latency, idle billing and data boundaries can dominate the CLI. A local Chromium trial measures none of those charges. |

The [MCP adapter][mcp] starts the current executable for CLI-backed tools. [Retina’s adapter](mcp.blood) also starts a child process. A long-running MCP connection still pays that cost. A Blood dispatcher could remove it, provided it preserves command deadlines, output limits, permissions and fault isolation. Measure MCP separately from direct CLI trials.

Two shortcuts deserve special attention. [Explicit URL reads][read] try Markdown and documentation discovery before HTML extraction. [Saved flows][flow] learn a task’s first-party requests for HTTP replay. A Blood implementation that just skips opening Chrome on a documentation page would need to beat upstream’s browser-free path too.

## Which other tools would we be competing with?

A tool's place in the stack determines the right comparison. A lower-level client can be fast because its caller has to do more work. Match the end state, retries and guarantees.

| Layer | Related projects | A fair comparison |
|---|---|---|
| Engine | [Chromium](https://www.chromium.org/), [Firefox](https://firefox-source-docs.mozilla.org/), [Lightpanda](https://lightpanda.io/) | Load the same page, run its scripts, verify the DOM and measure startup, steady-state memory, compatibility and latency. A CDP endpoint can support only part of the protocol. |
| Browser client | [Puppeteer](https://pptr.dev/), [Playwright](https://playwright.dev/docs/intro), [Selenium](https://www.selenium.dev/documentation/webdriver/) | Use a persistent client with equivalent actionability checks. Include an already-attached CDP client to estimate the protocol floor. Playwright and Puppeteer are adjacent libraries. Neither is required on the native Chromium command path traced above. |
| Driver or protocol | [CDP](https://chromedevtools.github.io/devtools-protocol/), [WebDriver BiDi](https://w3c.github.io/webdriver-bidi/), [ChromeDriver](https://developer.chrome.com/docs/chromedriver) | ChromeDriver implements WebDriver for Chrome. Both native CLIs in our test attach directly over CDP. Replacing a WebDriver bridge cannot accelerate that path. |
| Agent interface | [Playwright MCP](https://github.com/microsoft/playwright-mcp), [browser-use](https://github.com/browser-use/browser-use), [Stagehand](https://docs.stagehand.dev/) | Separate a tool server from an agent that plans its own steps. Test the same model and goal when possible. Include tool definitions, observations, retries and completion checks in the token budget. |
| Local data extraction | [Mozilla Readability](https://github.com/mozilla/readability), [Chrome’s accessibility tree](https://developer.chrome.com/docs/devtools/accessibility/reference) | Article text, rendered page text and actionable controls answer different questions. Grade the requested facts, labels, available actions and omissions before comparing byte counts. |

## A concrete optimization already in Retina

Consider one Save button inside `#panel` and thousands of unrelated siblings. The output can be a single line while the transport handles megabytes.

| Step | agent-browser 0.45.1 | Retina |
|---|---|---|
| Find the requested area | [Evaluate outermost selector matches][scope], collect remote objects and describe each DOM subtree with shadow piercing | [Resolve one selected root](capture/snapshot.blood), currently the first CSS match or a resolved ref |
| Read accessibility data | [Fetch the full AX tree][tree] as a typed response and filter it against the selected backend IDs. Check the document loader around capture. | Request `Accessibility.queryAXTree` on the resolved object. This limits the reply reaching Blood. Chromium can still do internal work elsewhere. |
| Reuse identity | Track documents and frames, handle out-of-process frames, stage observations and [maintain revision baselines][revision] | [Daemon-held bindings](refs.blood) associate backend IDs with expected roles, names and frame context. Recheck before acting. |
| Return updates | [Snapshot deltas][delta] support a full baseline, incremental updates and unchanged state | Retina 0.4 reuses parsed nodes and formatted lines in the daemon and sends ordered edits. It still queries the selected tree. |

This is an algorithmic advantage worth testing on **unique, narrow selectors**. Upstream supports multiple roots and additional frame and modal semantics. A fast result missing a second matching panel is an incorrect result on that task. Both implementations can benefit from more selective browser requests. The [before](benchmarks/review-previous.json) and [after](benchmarks/review-current.json) probes compare Retina versions only. [The three-way scoped harness](benchmarks/scoped.py) interleaves all three CLIs on a unique panel with 0, 500 or 2,000 unrelated siblings. It verifies the returned role and name, varies command order and reports medians after one warm-up. It does not establish equivalence for multi-match selectors.

The [three-way measurement](benchmarks/README.md) found a median of 20.41 ms for Retina and 278.52 ms for agent-browser at 2,000 unrelated siblings. The commands returned the same one-button view. This is a **13.6× improvement in scoped capture**. The small AI tasks used full snapshots, where that advantage did not apply.

## Where an order-of-magnitude gain could come from

**The speed limit depends on the workload.** In the [earlier normalized comparison](benchmarks/control.jsonl), agent-browser took 22.825 seconds across eight two-step tasks. Just 1.765 seconds fell outside the model requests, including all browser work, CLI launch and harness overhead. Even deleting that entire interval would cap speedup at 22.825 ÷ 21.060 ≈ **1.084×**, with unchanged inference. A tenfold reduction in that interval yields about **1.075×** end to end. This estimate is specific to the model, fixtures and timing boundary. Browser-only throughput or a remote browser can have a very different split.

| Rank | Candidate Blood project | Hypothesis and first experiment | Failure criterion |
|---|---|---|---|
| 1 | **Incremental observations** | Keep a daemon-side snapshot keyed by document, frame and node. Track invalidations, re-query dirty roots and return changed facts plus a revision. Test a 5,000-row dashboard with one edited amount, one removed row, a background change and a modal. Compare with upstream `snapshot --delta`, Retina’s current delta and a fresh full snapshot. | A missed update, stale action or inability to reconstruct the full state from revisions invalidates a speed claim. |
| 2 | **Verified short plans** | Let one model call request a bounded series of already-authorized actions with explicit preconditions, a stop condition and a final state assertion. Return the first unexpected state to the model. Compare with both tools’ batch modes, saved flows where supported and an ordinary one-step loop. | Extra side effects, retries hidden from accounting or lower task completion. Require approval before a purchase, send, publish or destructive change. |
| 3 | **Focused text extraction** | Stream a bounded response into a Blood document index. Return a heading, relevant table rows, citations and enough surrounding context. Benchmark upstream `read --outline`, `--filter`, Markdown and active-tab reads on static docs and JS-only pages. | Reduced answer accuracy, dropped qualifiers or sources, or presenting unauthenticated HTTP content as equivalent to the signed-in page. |
| 4 | **Fewer remote round trips** | Run a Blood sidecar close to a remote browser. Combine independent reads and transport only the needed fields. Compare the same operations over 0, 20 and 80 ms round-trip delay. Start with [annotated screenshots](capture.blood), which request a box model per label. | Changed ordering, wrong geometry or missing frames. Upstream already parallelizes some lookups, so compare actual request traces. |
| 5 | **Low-overhead capture** | [Retina’s WebM writer](recorder.blood) already reuses VP8 payloads from Chrome’s lossy WebP frames. Measure CPU, peak memory, frame drops, visual quality, bytes and time to playable file against FFmpeg-backed recording. | A smaller CPU bill bought with unacceptable file growth, missing frames or weaker output requirements. Match geometry, duration and quality. |

### A small first experiment with evidence behind it

In the [native rerun](benchmarks/rerun-native.jsonl) the two tools with monotonically increasing refs scored 3/8 on two-step decisions. The old tool recycled the same labels each time and scored 5/8. When the [control](benchmarks/rerun-normalized.jsonl) presented short local labels to every tool, all three produced identical model replies and scored 5/8. The previous implementation could send an old click to the wrong control. Recycling a browser handle would reintroduce that failure.

Keep the long-lived binding in the daemon. In an agent adapter, give the model short aliases for just the current observation. The adapter can associate the model call with a revision internally. Reject the whole response if the tab, document, frame or revision changed before dispatch. For example, the agent could choose `@e2` from revision 17, the adapter could resolve it to `@e2000038`, and revision 18 would invalidate that mapping. Role and name checks still run at the target. Test against both raw refs and the simple renumbering control. Count retries and error recovery as part of the cost.

This is evidence of model sensitivity on eight small fixtures. Additional models and larger pages are needed to see whether short aliases help in general. Retina 0.4 implements [revision-checked aliases](OBSERVE.md) through observe and at.

### Further work on selective browser reads

1. Assign a revision to a successful snapshot and store the exact selector, frame, document and rendering options. Accept a caller’s previous revision only if they match. Keep a bounded cache.
2. Treat accessibility changes, DOM changes and navigations as **invalidation hints**. An event stream may omit off-screen or previously unrequested nodes. Cross-root labels, selection state, layout-only changes and modal changes can invalidate more than the edited subtree.
3. Re-query the smallest reliable region. On a missed revision, uncertain scope, frame change or event overflow, fall back to a fresh full observation. Verify role, name, document and actionability at dispatch.
4. During development, refresh independently after every change and compare reconstructed observations, including focus, errors, changed prices, hidden controls and the final browser state. Time the candidate separately from this oracle.
5. Return a compact answer such as `revision 17 → 18 · quantity 1 → 2 · total $24 → $48 · Save enabled`. Expose a full snapshot on demand. The goal is fewer prompt tokens, fewer model calls and lower browser work together.

**Promotion gate.** Require zero wrong-target actions in the regression suite and no degradation in graded success. Report p50/p95 latency, CDP calls and bytes, CPU and peak RSS by process, model input/output tokens, retries, full-refresh frequency and total cost per successful task. Include failures in the numerator. Separate cold launch from warm action loops, use randomized paired order, match Chromium and model versions, and repeat with multiple seeds. The [upstream microbenchmarks][bench] and [skill evaluations][evals] measure different parts of this system. Neither alone establishes an end-to-end win.

A full browser rewrite would entail JavaScript execution, HTML/CSS layout, networking, storage, accessibility, graphics, process isolation and ongoing web compatibility work. Test alternate engines against the actual task mix before committing to that scope. The small, independently useful Blood component here is the **observation engine**, which could serve other CDP clients as well as Retina.

[upstream]: https://github.com/vercel-labs/agent-browser/tree/d0f06133e8e30f699c6ac7d435e4dd04c899beea
[package]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/package.json
[launcher]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/bin/agent-browser.js#L1-L12
[bench]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/benchmarks/README.md
[evals]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/evals/README.md
[main]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/main.rs#L1760-L1775
[connection]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/connection.rs
[daemon]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/daemon.rs#L706-L760
[actions]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/actions.rs#L5113
[cdp]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/cdp/client.rs#L1287-L1332
[install]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/install.rs
[snap]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/snapshot.rs#L696-L764
[click]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/interaction.rs#L69-L126
[hit]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/click_point.rs#L215-L334
[cargo]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/Cargo.toml
[lock]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/Cargo.lock
[auth]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/auth.rs
[state]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/state.rs
[shots]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/screenshot.rs
[diff]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/diff.rs
[record]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/recording.rs#L738-L860
[a11y]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/a11y/mod.rs
[react]: https://github.com/vercel-labs/agent-browser/tree/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/react
[dashboard]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/packages/dashboard/package.json
[build]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/build.rs
[chat]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/stream/chat.rs
[mcp]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/mcp.rs#L5210-L5323
[skills]: https://github.com/vercel-labs/agent-browser/tree/d0f06133e8e30f699c6ac7d435e4dd04c899beea/skills
[eve]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/packages/@agent-browser/eve/README.md
[sandbox]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/packages/@agent-browser/sandbox/README.md
[providers]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/providers.rs
[read]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/commands.mdx#L120-L135
[flow]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/flow/mod.rs
[scope]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/snapshot.rs#L1802-L1868
[tree]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/snapshot.rs#L1007-L1138
[revision]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/cli/src/native/actions.rs#L756-L782
[delta]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/commands.mdx#L408-L420
[plugins]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/plugins.mdx
[webmcp]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/webmcp.mdx
[poppy]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/poppy.mdx
[ios]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/ios.mdx
[firefox]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/engines/firefox.mdx
[lightpanda]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/engines/lightpanda.mdx
[obscura]: https://github.com/vercel-labs/agent-browser/blob/d0f06133e8e30f699c6ac7d435e4dd04c899beea/docs/content/docs/engines/obscura.mdx
