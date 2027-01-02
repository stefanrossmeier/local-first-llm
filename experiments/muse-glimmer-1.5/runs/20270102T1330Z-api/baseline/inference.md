# Inference benchmark

Two uncached samples per context. TTFT is client time to first streamed text.
Prefill and decode rates come from llama.cpp timings.

| Prompt tokens | Prefill tok/s | Decode tok/s | TTFT s | Wall s | Draft accepted / proposed |
|---:|---:|---:|---:|---:|---:|
| 1,024 | 123.54 | 15.78 | 8.290 | 16.337 | — |
| 4,096 | 123.42 | 15.40 | 33.189 | 41.435 | — |
| 8,192 | 122.08 | 15.46 | 67.104 | 75.321 | — |
| 16,384 | 113.78 | 14.51 | 144.071 | 152.830 | — |
| 28,672 | 103.14 | 13.86 | 278.009 | 287.176 | — |

## Prefix reuse at 8,192 tokens

| Request | Reused tokens (median) | TTFT s (median) |
|---|---:|---:|
| cold | 0 | 75.686 |
| changed suffix | 8,181 | 0.279 |

## Concurrent requests at 4,096 tokens each

| Clients | Slots used | Group wall s | Aggregate output tokens/s incl. prefill |
|---:|---|---:|---:|
| 1 | 1 | 45.911 | 2.79 |
| 2 | 0, 1 | 88.553 | 2.89 |
