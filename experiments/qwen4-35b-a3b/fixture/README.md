# Qwen4 editor benchmark fixture

The release marker is: LOCAL-QWEN4-READY-731

`src/normalize.py` must remove duplicate integers, preserving their first
occurrence order. It must handle empty input and leave the input unchanged.
For example, `[3, 1, 3, 2, 1]` must become `[3, 1, 2]`.

The implementation currently sorts the values, which violates that contract.
This tiny public fixture is the only workspace needed for the editor benchmark.
