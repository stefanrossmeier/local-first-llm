# Public fixture coding/tool benchmark

scripted public-fixture API tool loops; not VS Code UI

Measurement complete: True; all tasks passed: True.

| Effort | Task | Pass | Median task wall |
|---|---|---:|---:|
| none | marker | 3/3 | 19.70 s |
| none | repair | 3/3 | 40.86 s |
| low | marker | 3/3 | 16.74 s |
| low | repair | 3/3 | 31.61 s |

Repair checks six cases including order, duplicates, negatives, empty input, and input immutability. Execution accepts a restricted AST subset in a CPU/time-limited subprocess (memory rlimit only on Linux). These tiny tasks do not establish broad coding quality.
