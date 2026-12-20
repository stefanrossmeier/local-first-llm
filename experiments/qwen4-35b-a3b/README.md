# Qwen4-35B-A3B experiment evidence

See [the experiment report](../../docs/qwen4-35b-a3b-experiment.md).

The immutable model profile is `config/model-profiles/qwen4-35b-a3b.env`.
The `qwen4-35b-a3b-mtp` profile changes only native MTP. Its runs are kept under
`experiments/qwen4-35b-a3b-mtp/runs/` so results cannot be mistaken for baseline.

`fixture/` is a tiny public coding workspace with a known ordering bug. Scripted
API tests and actual VS Code tests use the same contract. The original fixture
stays buggy; submit proposed repairs to the test harness rather than changing it.

Every run has a timestamped directory. Raw result JSON is the source of truth.
Do not edit recorded results. Add a new run for a changed model/runtime/profile.
Private source text and raw editor request bodies must stay out of public runs.

## Published runs (2026-12-20)

- `runs/20261220T194743Z-inference/`: successful baseline context/cache/concurrency suite.
- `runs/20261220T195810Z-coding/`: all 12 baseline scripted tasks passed.
- `../qwen4-35b-a3b-mtp/runs/20261220T200129Z-inference/`: successful, runtime-verified MTP comparison.
- `../qwen4-35b-a3b-mtp/runs/20261220T201158Z-coding/`: all 12 MTP scripted tasks passed.
- `../qwen4-35b-a3b-mtp/runs/20261220T201451Z-copilot-qwen4-editor/`: default-Agent task failed through repeated compaction; retained as failure evidence.
- `../qwen4-35b-a3b-mtp/runs/20261220T201926Z-copilot-qwen4-editor-focused/`: three actual editor tasks passed; returned fix also passed six checks.

The earlier MTP attempt `20261220T195901Z-inference` is explicitly invalid: the old lifecycle scripts reused the baseline listener. Its `INVALID.md` explains why it is excluded. The replacement run verifies the listener PID and actual MTP activation. Settings-on-disk alone are not runtime proof.
