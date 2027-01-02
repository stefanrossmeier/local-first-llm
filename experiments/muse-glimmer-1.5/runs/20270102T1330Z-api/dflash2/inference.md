# Inference benchmark

Two uncached samples per context. TTFT is client time to first streamed text.
Prefill and decode rates come from llama.cpp timings.

| Prompt tokens | Prefill tok/s | Decode tok/s | TTFT s | Wall s | Draft accepted / proposed |
|---:|---:|---:|---:|---:|---:|
| 1,024 | 110.61 | 24.72 | 9.258 | 14.595 | 185/470 |
| 4,096 | 109.01 | 33.21 | 37.575 | 41.978 | 200/374 |
| 8,192 | 107.87 | 16.55 | 75.947 | 83.622 | 159/625 |
| 16,384 | 105.03 | 17.55 | 155.997 | 163.356 | 167/594 |
| 28,672 | 100.00 | 24.31 | 286.722 | 291.948 | 196/402 |

## Prefix reuse at 8,192 tokens

| Request | Reused tokens (median) | TTFT s (median) |
|---|---:|---:|
| cold | 0 | 74.452 |
| changed suffix | 8,181 | 0.289 |

## Concurrent requests at 4,096 tokens each

| Clients | Slots used | Group wall s | Aggregate output tokens/s incl. prefill |
|---:|---|---:|---:|
| 1 | 1 | 37.722 | 3.39 |
| 2 | 0, 1 | 74.478 | 3.44 |
