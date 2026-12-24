# Compatibility plan

Baseline [agent-browser 335ab46](https://github.com/vercel-labs/agent-browser/blob/335ab46ba904ae5f899f7024edbcd93d2464e705/README.md#commands). The public CLI, flags, JSON schemas, errors and observable browser behavior define the target. No group is complete yet.

| Group | Working subset | Remaining examples |
|---|---|---|
| Navigate and read | open, reload, DOM snapshot, get text/title/url | accessibility tree, navigation completion, history, structured output |
| Interact | DOM click and fill | trusted pointer/key events, locators, uploads, select, drag |
| Wait | text | URL, element states, network idle |
| Capture | viewport PNG and PDF | full page, annotations, recordings, downloads, diffs |
| Page and network state | — | storage, cookies, request interception, settings |
| Tabs, frames and dialogs | create and close a tab by ID | tab selection, frames, dialog handling |
| Debug and performance | — | console, tracing, inspection, accessibility audits |
| Sessions and auth | explicit tab ID only | browser isolation, profiles, permission controls |
| Agents and integrations | — | MCP, plugins, batch operations |
| Observe | — | streaming and dashboard |
| Setup | loopback Chromium connection | managed launch, installs, diagnostics, packaging |

First build a differential runner against the pinned release on disposable local fixtures. Compare exit codes, stable output fields, screenshots and resulting DOM state. Include delayed loading, redirects, removed nodes, failed actions and concurrent tabs. Track options individually. Require green cross-platform tests and documented engine/provider coverage before claiming parity. Upstream also supports other engines, mobile Safari and hosted browsers. Their support depends on access to those environments.
