# Context scaling benchmark

Synthetic code workload, thinking disabled, unique leading nonce per run to avoid intentional prefix reuse.

| Target | Actual prompt | PP tok/s | TG tok/s | TTFT | visible TTFT | TPOT | E2E | peak process RSS |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,024 | 1,026 | 610.3 | 62.3 | 1.68 s | 1.68 s | 16.7 ms | 5.95 s | 6.81 GB |
| 4,096 | 4,098 | 434.0 | 58.1 | 9.44 s | 9.45 s | 17.4 ms | 13.88 s | 7.14 GB |
| 8,192 | 8,178 | 373.7 | 66.7 | 21.88 s | 21.88 s | 15.0 ms | 25.72 s | 7.33 GB |
| 16,384 | 16,394 | 339.1 | 60.9 | 48.35 s | 48.35 s | 16.5 ms | 52.57 s | 7.54 GB |
| 32,768 | 32,421 | 322.6 | 61.5 | 100.54 s | 100.54 s | 16.3 ms | 104.72 s | 7.58 GB |

PP = prompt processing/prefill throughput. TG = token generation/decode throughput. TTFT = model time to first token. TPOT = approximate time per output token after the first.

Peak process RSS is a best-effort host-process measurement from `ps`; it is not the same as oMLX's MLX-active-memory metric.
