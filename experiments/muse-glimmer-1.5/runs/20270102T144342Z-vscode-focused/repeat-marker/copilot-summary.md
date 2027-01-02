# VS Code Copilot measurement

Proxy-observed model calls. Excludes VS Code rendering, user approvals and tool execution time.

| Request | Valid | Tools | Prompt | Cached | Provider TTFT | Proxy first event | First content delta | First tool | Wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | True | 41 | 21400 | 0 | — | 213.78 | 214.65 | 215.18 | 217.67 |
| 2 | True | 41 | 21686 | 21556 | — | 1.76 | 2.46 | — | 2.63 |

Valid completed calls: 2/2. Excluded other-model/scripted calls: 0.

All times are seconds. First content delta excludes reasoning/tool deltas and may contain internal compaction summaries. Cache counts come from provider usage. Tool-result messages and decode rates remain in JSON.
