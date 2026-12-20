# Context scaling benchmark

Synthetic code workload, thinking disabled, unique leading nonce per run to avoid intentional prefix reuse.

| Target | Actual prompt | PP tok/s | TG tok/s | TTFT | visible TTFT | TPOT | E2E | peak process RSS |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,024 | 1,025 | 566.5 | 50.6 | 1.83 s | 1.83 s | 19.8 ms | 6.90 s | 1.07 GB |
| 4,096 | 4,100 | 432.8 | 49.1 | 9.54 s | 9.54 s | 20.4 ms | 14.75 s | 1.30 GB |
| 8,192 | 8,192 | 392.7 | 46.5 | 20.87 s | 20.87 s | 21.6 ms | 26.38 s | 1.51 GB |
| 16,384 | 16,394 | 366.2 | 47.1 | 44.77 s | 44.77 s | 21.3 ms | 50.22 s | 1.69 GB |
| 32,768 | 32,424 | 343.9 | 45.9 | 94.35 s | 94.35 s | 21.9 ms | 99.94 s | 2.01 GB |

PP = prompt processing/prefill throughput. TG = token generation/decode throughput. TTFT = model time to first token. TPOT = approximate time per output token after the first.

Peak process RSS is a best-effort host-process measurement from `ps`; it is not the same as oMLX's MLX-active-memory metric.
