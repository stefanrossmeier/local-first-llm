# Qwen4-35B-A3B local experiment

For normal use, see [Start and stop Qwen4 in VS Code](qwen4-quickstart.md).

Qwen4 runs locally on the M4 Pro / 48 GB Mac with PLE SSD offload. At ~8K,
baseline decode measured **46.5 tok/s** and native MTP **66.7 tok/s**. The
included **Local Qwen4** agent completed real VS Code tasks in **31 s cold,
8 s for a coding follow-up, and 9 s in a warm new chat**. The normal Agent
configuration failed through repeated compaction; the focused agent is the
measured working setup. The shared [model overview](../README.md#model-performance-overview)
compares this experiment with every previously measured model/format.

## Reproducible configuration

- Model: `mlx-community/Qwen4-35B-A3B-oQ4e-mtp`.
- Revision: `b2ba2a33a33b9885ec2795ad418bcf54735499d1`.
- Checkpoint download: 35,221,034,500 bytes including metadata/tokenizer files.
- Runtime available at inspection: oMLX 0.8.7, MLX 0.32.5,
  mlx-lm 0.32.3.dev8+g0d4d3d04f, mlx-vlm 0.8.1.
- Local context budget: 32,768 tokens. VS Code advertises 28,672 input + 4,096 output.
- The checkpoint needs its bundled tokenizer/chat-rendering Python. Per-model
  `trust_remote_code=true` is enabled. All four Python files match Qwen's official
  snapshot `c93e56b88723044caa5fb44d752795e41f7a0cc8` byte for byte; see
  `experiments/qwen4-35b-a3b/tokenizer-provenance.json`. This executes code from
  the pinned checkpoint, so review that source when choosing another revision.
- PLE embedding table SSD offload enabled; native MTP disabled in baseline and
  enabled in the paired MTP profile. ANE prefill, KV compression, SpecPrefill,
  DFlash, oQ A8 and expert offload disabled in both.
- Prefix caching remains enabled. Synthetic context prompts use unique leading
  nonces; prefix tests deliberately reuse a prefix. A cold prefix is not a cold
  process/model load, and SSD mmap pages may remain in the OS file cache.
- Synthetic speed suites disable reasoning. Coding tests cover off and low;
  VS Code defaults to low. The Qwen4 tokenizer accepts low/high/xhigh/off;
  **medium is unsupported**. Thinking-on and effort-off cannot be combined.
- This is a text/tool experiment. Image/video quality and the advertised 1M
  context are outside the measured scope; the editor advertises vision=false.

The [official model](https://huggingface.co/Qwen/Qwen4-35B-A3B) is an Apache-2.0
multimodal MoE. Its roughly 35B backbone has additional PLE embeddings; fitting a
35B 4-bit model is not sufficient evidence that the full checkpoint fits. The
[selected conversion](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp)
includes the MTP head. Offloading PLE uses the local SSD and OS page cache; it
does not make the entire working set free of memory pressure.

## Setup and repeat the experiment

```bash
./scripts/setup-qwen4.sh
./scripts/run-qwen4-experiment.sh
```

The setup checks oMLX >= 0.8.7 and does not silently upgrade an existing runtime.
It selects the pinned model, downloads it into the existing `$MODEL_ROOT`, and
merges only that model's settings. Allow about 36 GB of download space plus
prefix-cache/log headroom. It preserves the previous models and providers.

To run individual suites or choose an everyday profile:

```bash
./scripts/select-model-profile.sh qwen4-35b-a3b   # or qwen4-35b-a3b-mtp
./scripts/configure-omlx-model.sh
./scripts/start.sh
./scripts/run-inference-benchmarks.sh
./scripts/run-coding-benchmarks.sh
```

Changing a setting on disk requires restarting this stack. The inference suite
measures two requests each near 1K/4K/8K/16K/32K, two requests with a shared prefix and changed final question, then concurrency 1/2/4/8 with 4K prompts. The largest prompt
reserves output space. Each run records actual prompt/output/cache counts, PP,
TG, TTFT, approximate TPOT, wall time, process RSS, and optional runtime status.
Memory fields named `_gb` in the inherited JSON schema use binary GiB; RSS
and MLX active memory are different measures. Interactive goodput requires TTFT <= 15 s and user TG >= 30 tok/s. Concurrency
failures cause a nonzero exit; zero goodput alone is a valid performance result.

The coding suite makes real OpenAI-compatible streaming/tool requests through
the same proxy as VS Code. For each of off/low reasoning it repeats three times:

1. Read the fixture README via a tool and report its exact release marker.
2. Read the contract and source; submit a repair that passes six functional
   checks including preserving order and not mutating input; finish after
   receiving the tool result.

Generated repairs are checked using a restricted Python AST and a CPU/wall-time
limited subprocess. These tiny correctness tasks measure integration and a
specific bug repair, not general coding capability. Scripted calls carry a
workload header and are excluded from editor summaries.

## VS Code configuration and measured protocol

```bash
./scripts/install-vscode-model.py --install-agent --check
./scripts/install-vscode-model.py --install-agent
```

The installer backs up `~/Library/Application Support/Code/User/chatLanguageModels.json`
and merges the Qwen4 provider without changing other providers. For custom ports
pass `--host` and `--port`; for another VS Code profile pass `--target`. It fails
on JSONC/comments rather than stripping them. You can instead merge
`config/chatLanguageModels.provider.qwen4-35b-a3b.json` using
**Chat: Manage Language Models → Add Models → Custom Endpoint**.

The optional `--install-agent` also installs `config/local-qwen4.agent.md` to
`~/.copilot/agents/local-qwen4.agent.md`, preserving a backup if that file differs.
Choose **Local Qwen4** in the agent picker and **Qwen4 35B-A3B MLX / Low** in the
model picker. This limits tools to read/search/edit/execute without changing the
normal Agent or global tool switches. The measured profile advertised 11 tools.
Use this profile for the public `experiments/qwen4-35b-a3b/fixture` test below.

```bash
./scripts/copilot-experiment.sh start qwen4-editor
```

In a fresh chat send:

> Read README.md using a workspace tool. Reply with only the exact release marker.

Then in the same chat send:

> Read src/normalize.py using a workspace tool. Explain the bug and show the
> corrected function that meets README.md. Do not edit any files.

Record correctness, any tool approvals/retries, the observed UI task duration,
and subjective responsiveness in the generated `notes.md`. Repeat in another
fresh chat for a warm-prefix comparison; a fresh chat can still reuse cached
system/tools. Keep other API clients idle during the editor capture.

```bash
./scripts/copilot-experiment.sh finish
```

The capture exports model-call wall/TTFT, first reasoning, first content delta,
first tool delta, token/cache counts, schema characters, and tool-result message
counts. **Proxy timing excludes tool execution, approvals, and UI rendering**;
sum of model-call walls is not end-to-end editor task latency. An empty capture,
HTTP error, unfinished response, or streaming error is not successful evidence.
A first content delta can be an internal compaction summary and does not prove
that an answer appeared in the UI. HTTP success alone does not establish task
correctness; record the actual outcome. Only genuine editor activity may be
described as a VS Code benchmark. The
[VS Code model guide](https://code.visualstudio.com/docs/agent-customization/language-models)
describes current Custom Endpoint support.

## Measurements

Both inference and scripted coding suites completed on 2026-12-20. The actual editor configurations are measured separately below.

[Baseline raw data](../experiments/qwen4-35b-a3b/runs/20261220T194743Z-inference/context-scaling.json), [MTP raw data](../experiments/qwen4-35b-a3b-mtp/runs/20261220T200129Z-inference/context-scaling.json).

| Target | Baseline PP | MTP PP | Baseline TG | MTP TG | Baseline TTFT | MTP TTFT | Decode gain |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,024 | 566.5 | 610.3 | 50.6 | 62.3 | 1.83 s | 1.68 s | 23.0% |
| 4,096 | 432.8 | 434.0 | 49.1 | 58.1 | 9.54 s | 9.44 s | 18.2% |
| 8,192 | 392.7 | 373.7 | 46.5 | 66.7 | 20.87 s | 21.88 s | 43.6% |
| 16,384 | 366.2 | 339.1 | 47.1 | 60.9 | 44.77 s | 48.35 s | 29.4% |
| 32,768 | 343.9 | 322.6 | 45.9 | 61.5 | 94.35 s | 100.54 s | 34.0% |

PP/TG are tokens/sec; each cell is the median of two requests with 256 output tokens and reasoning off. The ~32K prompts reserve output space and contain about 32.4K actual tokens. MTP improves decode while leaving prefill as the main cost. Its ~8K median model-call wall is about 25.7 s versus 26.4 s baseline; ~32K is about 104.7 s versus 99.9 s. A decode gain is not the same as an end-to-end gain.

MTP was confirmed active in runtime logs, including draft acceptance counts. The first 1K MTP sample includes path/shape warm-up: 50.4 versus 74.2 tok/s on its second sample. The 32K runs produced memory-pressure/reclaim events. The optional compiled native extension packages were unavailable; built-in Qwen4 fused patches were active.

### Prefix reuse

| Profile | Cold TTFT | Warm TTFT | Cached tokens | Cold wall | Warm wall |
|---|---:|---:|---:|---:|---:|
| Baseline | 20.88 s | 6.29 s | 6,144 | 23.57 s | 9.02 s |
| MTP | 22.13 s | 6.66 s | 6,144 | 24.24 s | 8.56 s |

Each request produces 128 tokens. Cache reuse saves much more time than native MTP in these short responses.

### Concurrency and interactive goodput

| Profile | Concurrent | Aggregate output tok/s | p95 TTFT | Median user TG | SLO passes |
|---|---:|---:|---:|---:|---:|
| Baseline | 1 | 11.1 | 8.87 s | 49.0 | 1/1 |
| Baseline | 2 | 10.7 | 20.75 s | 30.2 | 0/2 |
| Baseline | 4 | 10.7 | 43.97 s | 13.1 | 0/4 |
| Baseline | 8 | 10.5 | 91.87 s | 11.2 | 0/8 |
| MTP | 1 | 11.5 | 9.37 s | 71.6 | 1/1 |
| MTP | 2 | 10.8 | 21.11 s | 38.4 | 0/2 |
| MTP | 4 | 10.4 | 45.46 s | 12.4 | 0/4 |
| MTP | 8 | 10.5 | 92.20 s | 13.2 | 0/8 |

All requests completed. Only concurrency 1 met the defined TTFT <= 15 s / TG >= 30 tok/s target. Aggregate output includes cold prompt processing, so it is much lower than decode-only TG. This configuration suits one interactive agent better than several independent cold-context agents.

### Scripted tool use and code repair

| Profile | Effort | Marker pass / median task wall | Repair pass / median task wall |
|---|---|---:|---:|
| Baseline | off | 3/3 / 1.94 s | 3/3 / 5.30 s |
| Baseline | low | 3/3 / 2.52 s | 3/3 / 5.65 s |
| MTP | off | 3/3 / 1.78 s | 3/3 / 4.24 s |
| MTP | low | 3/3 / 2.17 s | 3/3 / 4.62 s |

All 24 tasks passed, including their tool round trips; every repair passed all six checks. These are small public-fixture API tasks, not VS Code task timings or a broad model-quality score.

### Actual VS Code results

Tested with VS Code 1.151.1 and built-in Copilot 0.79.0, Low effort, the same
Qwen4 checkpoint, MTP and 32K profile. All file content came from the public
fixture; raw source-containing request logging and previews were disabled.

| Editor configuration | Tools / schema characters | First prompt | Outcome |
|---|---:|---:|---|
| Normal Agent | 27 / 67,889 | 27,497 | File reads worked, but repeated compaction/rereads prevented a final marker. Cancelled at the UI's 2m42s. |
| Local Qwen4 agent | 11 / 12,886 | 9,663 | All three tasks succeeded; context usage stayed around 31–32%. |

The normal Agent's first model TTFT was 83.03 s. Subsequent requests reused
prefixes, but the client still compacted repeatedly. HTTP/model-call completion
therefore did **not** establish task success. This failure is retained in the
[default-Agent capture](../experiments/qwen4-35b-a3b-mtp/runs/20261220T201451Z-copilot-qwen4-editor/notes.md).
The focused profile changes its tool set and short agent instructions together;
this is a practical configuration comparison, not a single-variable study.

| Working-profile task | Model calls | First-call TTFT | First-call cached tokens | UI task duration, rounded | Result |
|---|---:|---:|---:|---:|---|
| Fresh chat, cold-prefix README marker | 2 | 26.30 s | 0 | 31 s | Exact marker returned after reading the file |
| Same-chat code review | 2 | 1.12 s | 9,659 | 8 s | Correct bug diagnosis and fixes; no files edited |
| New chat, warm server, README marker | 3 | 4.80 s | 8,192 | 9 s | Found and read README; exact marker returned |

The returned `list(dict.fromkeys(values))` correction was transcribed from the
actual UI Accessible View and passed all six fixture checks. See the
[working editor capture](../experiments/qwen4-35b-a3b-mtp/runs/20261220T201926Z-copilot-qwen4-editor-focused/copilot-summary.md),
[task notes](../experiments/qwen4-35b-a3b-mtp/runs/20261220T201926Z-copilot-qwen4-editor-focused/notes.md), and
[fix validation](../experiments/qwen4-35b-a3b-mtp/runs/20261220T201926Z-copilot-qwen4-editor-focused/editor-fix-validation.json).
All seven working-profile model calls completed successfully. UI times are
rounded values reported by VS Code, rather than high-resolution stopwatch
measurements. The proxy tables retain per-call metrics separately.

For everyday use, select **Local Qwen4 → Qwen4 35B-A3B MLX → Low**. The profile
keeps reading, searching, editing and terminal tools available, with existing
manual permissions. MTP helps decode and the tiny coding tasks, but cache reuse
and tool/context size dominate short editor turns. First use still incurs
roughly a 30-second cold-prefix wait in this measured profile. Keep the 32K
budget as a ceiling rather than filling it for every task.

### Evidence and lifecycle validation

- [Baseline inference](../experiments/qwen4-35b-a3b/runs/20261220T194743Z-inference/benchmark-summary.md)
- [MTP inference](../experiments/qwen4-35b-a3b-mtp/runs/20261220T200129Z-inference/benchmark-summary.md)
- [Baseline coding](../experiments/qwen4-35b-a3b/runs/20261220T195810Z-coding/coding-results.md)
- [MTP coding](../experiments/qwen4-35b-a3b-mtp/runs/20261220T201158Z-coding/coding-results.md)

The first MTP attempt was invalid: the old stop script missed the renamed `omlx-server` process, and startup mistook its occupied port for readiness. It is retained with `INVALID.md` and excluded from every table. The corrected lifecycle checks require the tracked PID to own the listener and refuse untracked occupied ports. The background launcher now creates independent process sessions, so the stack survives its launching shell. Neither fix changes model request construction.

Regression checks cover process ownership, independent launch sessions, code validation, provider preservation, and capture filtering:

```bash
copilot-proxy/.venv/bin/python -m unittest discover -s tests -v
```

All 13 checks passed. Shell syntax and Python compilation were also checked.

## Interpretation limits

Short synthetic decode samples, two context repetitions and one concurrency
group per level are engineering measurements, not statistically robust
population estimates. A p95 of eight requests is a small-sample tail statistic.
Reasoning, prompt composition, cache state, SSD page cache, thermal state and
other application load can materially affect results. Previous Qwen3.8 runs use
an older runtime and a different architecture; comparisons are historical,
not controlled model-only A/B tests. The default-Agent task was cancelled by the operator after 162 seconds; this
records an unsuccessful task within that budget, rather than an HTTP failure
or proof that it could never finish. No energy-per-token claim is made.
