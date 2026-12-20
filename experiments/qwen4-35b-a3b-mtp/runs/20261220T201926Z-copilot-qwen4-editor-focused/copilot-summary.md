# VS Code Copilot measurement

Proxy-observed model calls. Excludes VS Code rendering, user approvals and tool execution time.

| Request | Valid | Tools | Prompt | Cached | TTFT | First content delta | First tool | Wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | True | 11 | 9663 | 0 | 26.30 | — | 27.51 | 27.51 |
| 2 | True | 11 | 9879 | 9659 | 0.91 | 3.87 | — | 3.89 |
| 3 | True | 11 | 9938 | 9659 | 1.12 | — | 1.70 | 1.70 |
| 4 | True | 11 | 10038 | 9934 | 0.61 | 1.23 | — | 6.42 |
| 5 | True | 11 | 9661 | 8192 | 4.80 | — | 5.66 | 5.66 |
| 6 | True | 11 | 9735 | 9657 | 0.49 | — | 1.43 | 1.43 |
| 7 | True | 11 | 9920 | 9731 | 0.83 | 2.28 | — | 2.34 |

Valid completed calls: 7/7. Excluded other-model/scripted calls: 0.

All times are seconds. First content delta excludes reasoning/tool deltas and may contain internal compaction summaries. Cache counts come from provider usage. Tool-result messages and decode rates remain in JSON.
