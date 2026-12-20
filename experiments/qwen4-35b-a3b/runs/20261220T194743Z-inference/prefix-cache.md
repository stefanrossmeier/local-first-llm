# Prefix-cache benchmark

Two requests share the same large system-prefix and differ only in the final user question.

| Run | Prompt | Cached | Cached % | PP tok/s | TG tok/s | TTFT | visible TTFT | E2E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cold | 8,195 | 0 | 0.0% | 392.6 | 47.6 | 20.88 s | 20.88 s | 23.57 s |
| warm | 8,194 | 6,144 | 75.0% | 325.9 | 47.0 | 6.29 s | 6.29 s | 9.02 s |

Cold/warm TTFT speedup: **3.32×**
