# VS Code Copilot measurement

Proxy-observed model calls. Excludes VS Code rendering, user approvals and tool execution time.

| Request | Valid | Tools | Prompt | Cached | Provider TTFT | Proxy first event | First content delta | First tool | Wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | False | 64 | — | — | — | — | — | — | 93.37 |

Valid completed calls: 0/1. Excluded other-model/scripted calls: 0.

All times are seconds. First content delta excludes reasoning/tool deltas and may contain internal compaction summaries. Cache counts come from provider usage. Tool-result messages and decode rates remain in JSON.
