# API run notes

Both profiles recorded all 17 inference requests and 12 coding trials.
Both inference JSON files mark the suite complete, and both coding JSON files
mark the measurement complete with every task passing.

The launcher was edited while this run was active. Its shell reported a parse
error after the two profiles wrote their results and stopped. The saved
datasets were checked for completeness, and the final launcher passed Bash
syntax validation.

Baseline RSS sampling began during the second 28,672-token request. DFlash-2
RSS sampling began at the start of its benchmark.
