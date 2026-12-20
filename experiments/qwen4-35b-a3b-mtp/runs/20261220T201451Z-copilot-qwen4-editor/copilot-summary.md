# VS Code Copilot measurement

Proxy-observed model calls. Excludes VS Code rendering, user approvals and tool execution time.

| Request | Valid | Tools | Prompt | Cached | TTFT | First answer text | First tool | Wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | True | 27 | 27497 | 0 | 83.03 | — | 84.54 | 84.55 |
| 2 | True | 27 | 28868 | 27493 | 5.03 | 6.45 | — | 16.67 |
| 3 | True | 27 | 27894 | 24576 | 11.33 | — | 12.23 | 12.23 |
| 4 | True | 27 | 29265 | 27890 | 4.92 | 4.96 | — | 15.99 |
| 5 | True | 27 | 27926 | 25896 | 7.51 | — | 10.45 | 10.46 |
| 6 | True | 27 | 29297 | 27922 | 5.35 | 5.57 | — | 15.77 |
| 7 | True | 27 | 27910 | 25896 | 7.93 | 8.23 | — | 8.37 |

Valid completed calls: 7/7. Excluded other-model/scripted calls: 0.

All times are seconds. First answer text excludes reasoning and tool deltas. Cache counts come from provider usage. Tool-result messages and decode rates remain in JSON.
