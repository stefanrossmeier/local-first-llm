# Prefix-cache benchmark

Two requests share the same large system-prefix and differ only in the final user question.

| Run | Prompt | Cached | Cached % | PP tok/s | TG tok/s | TTFT | visible TTFT | E2E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cold | 8,199 | 0 | 0.0% | 370.4 | 61.0 | 22.13 s | 22.13 s | 24.24 s |
| warm | 8,198 | 6,144 | 74.9% | 308.4 | 67.8 | 6.66 s | 6.66 s | 8.56 s |

Cold/warm TTFT speedup: **3.32×**
