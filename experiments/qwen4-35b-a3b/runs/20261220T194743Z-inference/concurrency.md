# Concurrency and goodput benchmark

Good request SLO: TTFT ≤ 15 s and per-user TG ≥ 30 tok/s.

| Concurrent | Aggregate output | p50 TTFT | p95 TTFT | median user TG | peak queued | SLO pass | goodput | model mem | process RSS |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 11.1 tok/s | 8.87 s | 8.87 s | 49.0 tok/s | 0 | 1/1 | 0.087 req/s | 21.92 GB | 2.26 GB |
| 2 | 10.7 tok/s | 15.09 s | 20.75 s | 30.2 tok/s | 0 | 0/2 | 0.000 req/s | 21.92 GB | 2.27 GB |
| 4 | 10.7 tok/s | 33.36 s | 43.97 s | 13.1 tok/s | 2 | 0/4 | 0.000 req/s | 21.92 GB | 2.44 GB |
| 8 | 10.5 tok/s | 53.55 s | 91.87 s | 11.2 tok/s | 5 | 0/8 | 0.000 req/s | 21.92 GB | 2.50 GB |

Aggregate throughput can rise while goodput falls. Goodput counts only requests still meeting the interactive latency SLO.
Peak queued requests and model memory come from oMLX `/api/status` polling when that endpoint is available; raw status-derived deltas are retained in `concurrency.json`.
