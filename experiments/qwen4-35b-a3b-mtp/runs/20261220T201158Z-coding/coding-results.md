# Public fixture coding/tool benchmark

scripted public-fixture API tool loops; not VS Code UI

Measurement complete: True; all tasks passed: True.

| Effort | Task | Pass | Median task wall |
|---|---|---:|---:|
| off | marker | 3/3 | 1.78 s |
| off | repair | 3/3 | 4.24 s |
| low | marker | 3/3 | 2.17 s |
| low | repair | 3/3 | 4.62 s |

Repair checks six cases including order, duplicates, negatives, empty input, and input immutability. Execution accepts a restricted AST subset in a CPU/time-limited subprocess (memory rlimit only on Linux). These tiny tasks do not establish broad coding quality.
