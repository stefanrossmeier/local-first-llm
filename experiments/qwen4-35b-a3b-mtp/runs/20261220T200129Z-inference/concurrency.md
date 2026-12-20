# Concurrency and goodput benchmark

Good request SLO: TTFT ≤ 15 s and per-user TG ≥ 30 tok/s.

| Concurrent | Aggregate output | p50 TTFT | p95 TTFT | median user TG | peak queued | SLO pass | goodput | model mem | process RSS |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 11.5 tok/s | 9.37 s | 9.37 s | 71.6 tok/s | 0 | 1/1 | 0.090 req/s | 21.92 GB | 7.81 GB |
| 2 | 10.8 tok/s | 15.57 s | 21.11 s | 38.4 tok/s | 0 | 0/2 | 0.000 req/s | 21.92 GB | 7.77 GB |
| 4 | 10.4 tok/s | 28.96 s | 45.46 s | 12.4 tok/s | 2 | 0/4 | 0.000 req/s | 21.92 GB | 7.87 GB |
| 8 | 10.5 tok/s | 64.11 s | 92.20 s | 13.2 tok/s | 7 | 0/8 | 0.000 req/s | 21.92 GB | 8.17 GB |

Aggregate throughput can rise while goodput falls. Goodput counts only requests still meeting the interactive latency SLO.
Peak queued requests and model memory come from oMLX `/api/status` polling when that endpoint is available; raw status-derived deltas are retained in `concurrency.json`.
