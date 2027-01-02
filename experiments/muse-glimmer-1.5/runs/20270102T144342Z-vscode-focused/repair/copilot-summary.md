# VS Code Copilot measurement

Proxy-observed model calls. Excludes VS Code rendering, user approvals and tool execution time.

| Request | Valid | Tools | Prompt | Cached | Provider TTFT | Proxy first event | First content delta | First tool | Wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | True | 20 | 10914 | 0 | — | 108.32 | 108.66 | 109.86 | 114.48 |
| 2 | True | 20 | 11350 | 11175 | — | 2.56 | — | 3.97 | 8.15 |
| 3 | True | 20 | 11644 | 11574 | — | 1.29 | — | 1.82 | 3.39 |
| 4 | True | 20 | 11806 | 11736 | — | 1.32 | 1.50 | — | 3.55 |

Valid completed calls: 4/4. Excluded other-model/scripted calls: 0.

All times are seconds. First content delta excludes reasoning/tool deltas and may contain internal compaction summaries. Cache counts come from provider usage. Tool-result messages and decode rates remain in JSON.
