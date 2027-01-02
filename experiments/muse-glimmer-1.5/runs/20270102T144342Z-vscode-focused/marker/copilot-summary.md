# VS Code Copilot measurement

Proxy-observed model calls. Excludes VS Code rendering, user approvals and tool execution time.

| Request | Valid | Tools | Prompt | Cached | Provider TTFT | Proxy first event | First content delta | First tool | Wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | True | 67 | 21692 | 0 | — | 213.82 | 214.70 | 215.23 | 217.77 |
| 2 | True | 67 | 21976 | 21846 | — | 1.77 | 2.49 | — | 2.67 |

Valid completed calls: 2/2. Excluded other-model/scripted calls: 0.

All times are seconds. First content delta excludes reasoning/tool deltas and may contain internal compaction summaries. Cache counts come from provider usage. Tool-result messages and decode rates remain in JSON.
