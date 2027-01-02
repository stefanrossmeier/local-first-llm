# Muse Glimmer 1.5 30B on Apple Silicon

This experiment tests Meta's official INT4 Q4_K checkpoint with llama.cpp and
Metal on an Apple M4 Pro with 48 GiB of unified memory. The two profiles use
identical target weights, FP16 KV cache, and two 32,768-token slots. The
DFlash-2 profile adds Meta's matching INT4 drafter with up to seven draft
tokens per step.

[Meta model card](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) ·
[Official GGUF release](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) ·
[llama.cpp v1.3.0 source](https://github.com/ggml-org/llama.cpp/tree/e805ea6e42950253a1e01e3eb66f7fb147d5648b)

## Why DFlash-2 is used

We use DFlash-2 to test whether Muse can generate code and reasoning faster on
a single local GPU. Meta ships a matching INT4 drafter for the Muse Glimmer 1.5
checkpoint. During ordinary decoding, Muse advances one token at a time.
With DFlash-2, the smaller drafter proposes a block of continuation tokens and
the full Muse model checks the block in one verification pass. When several
proposals pass verification, one target pass can produce several output
tokens. Muse still controls which tokens are emitted. [Meta's speculative decoding guide](https://dev.meta.ai/docs/muse-glimmer/spec-decode)

This profile proposes up to seven tokens per step, matching the verification
width Meta reports for its M5 Max measurement. We kept the target
weights, context allocation and KV format fixed in the baseline so the
comparison isolates the effect of enabling the drafter in this setup.
[Meta's Apple Silicon measurements](https://research.meta.ai/blog/muse-glimmer-1-5#optimized-for-local-deployment)

The drafter adds a 1.88 GB weight file and extra verification work. The gain
depends on how many proposals Muse accepts. It primarily affects output
generation. A long prompt still needs prefill before generation starts, so
higher decode throughput can coexist with a longer time to first text. The
benchmarks therefore record prefill, first-text latency, decode rate, and
accepted and proposed drafts separately.

## Measured API results

The January 2, 2027 run retained 17 inference requests per profile, including
context scaling, live prefix reuse and concurrency. The table shows medians
of two uncached context-scaling requests. First text is measured from the client.

| Prompt tokens | Baseline prefill tok/s | DFlash-2 prefill tok/s | Baseline decode tok/s | DFlash-2 decode tok/s | Baseline first text s | DFlash-2 first text s |
|---:|---:|---:|---:|---:|---:|---:|
| 1,024 | 123.54 | 110.61 | 15.78 | 24.72 | 8.29 | 9.26 |
| 4,096 | 123.42 | 109.01 | 15.40 | 33.21 | 33.19 | 37.57 |
| 8,192 | 122.08 | 107.87 | 15.46 | 16.55 | 67.10 | 75.95 |
| 16,384 | 113.78 | 105.03 | 14.51 | 17.55 | 144.07 | 156.00 |
| 28,672 | 103.14 | 100.00 | 13.86 | 24.31 | 278.01 | 286.72 |

The 4,096-token samples show how much acceptance can vary. DFlash-2 decoded
at 21.17 and 45.26 tok/s on those two prompts. At 8,192 tokens it accepted
159 of 625 proposed draft tokens across both samples, and median decode rose
from 15.46 to 16.55 tok/s. The profiles ran sequentially, baseline first.

[Baseline raw inference](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/baseline/inference.json) ·
[DFlash-2 raw inference](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/dflash2/inference.json) ·
[Verified checkpoint hashes](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/checkpoint-verification.txt)

### Prefix reuse and concurrent requests

| Profile | 8K cold first text | 8K changed-suffix first text | Reused prompt tokens | 1 client output tok/s | 2 clients output tok/s |
|---|---:|---:|---:|---:|---:|
| Baseline | 75.69 s | 0.28 s | 8,181 | 2.79 | 2.89 |
| DFlash-2 | 74.45 s | 0.29 s | 8,181 | 3.39 | 3.44 |

The prefix figures are medians of two pairs. The concurrency figures report
aggregate output throughput including prefill, with 4,096 input tokens per
client. Both requests occupied separate slots in the two-client test.
[Baseline inference tables](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/baseline/inference.md) ·
[DFlash-2 inference tables](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/dflash2/inference.md)

### Coding and memory

Both profiles passed all 12 scripted coding trials. Each repair passed the
six fixture checks. The values below are medians of three trials per task
and effort.

| Effort | Task | Baseline wall | DFlash-2 wall |
|---|---|---:|---:|
| None | Marker | 19.70 s | 12.35 s |
| None | Repair | 40.86 s | 23.83 s |
| Low | Marker | 16.74 s | 11.54 s |
| Low | Repair | 31.61 s | 20.37 s |

Peak sampled process RSS was 15.34 GiB for baseline and 17.80 GiB for
DFlash-2. Baseline RSS sampling started during the second 28,672-token request.
Both profiles have system VM counters before and after the benchmark. The
complete run took about 67 minutes on this Mac.
[Baseline coding results](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/baseline/coding-results.md) ·
[DFlash-2 coding results](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/dflash2/coding-results.md) ·
[Full API evidence](../experiments/muse-glimmer-1.5/runs/20270102T1330Z-api/)

## Measured VS Code results

The editor run used VS Code 1.151.1, built-in Copilot Chat 0.79.0, the
Local harness, and the same DFlash-2 profile as the API run. It selected the
**Local Muse** agent and the loopback Custom Endpoint. VS Code recorded Low
thinking effort in the chat configuration and sent `reasoning_effort: medium`
on the captured API requests. The results describe those actual requests.

| Editor task | Result | Completed model calls | Elapsed |
|---|---|---:|---:|
| Initial marker read | Exact marker after a workspace tool call | 2 | 222.99 s |
| Repair in the same chat | Saved edit passed 6/6 fixture checks | 4 | 130.07 s |
| Marker read in a fresh chat | Exact marker after a workspace tool call | 2 | 220.63 s |

The cold marker's first call carried 67 tool schemas and 21,692 prompt
tokens. The tool-result call reused 21,846 of 21,976 prompt tokens. Its first
streamed event arrived in 1.77 s, compared with 213.82 s for the cold call.
The repair follow-up carried 20 tool schemas. Its first request processed a
fresh 10,914-token prompt, then the remaining calls reused most of their
prefixes. The fresh chat used 41 tools and sent 21,400 prompt tokens with no
cache hit on its first call. Its second call reused 21,556 prompt tokens.
The editor elapsed times include model calls and VS Code tool work.

[VS Code task results](../experiments/muse-glimmer-1.5/runs/20270102T144342Z-vscode-focused/editor-results.md) ·
[Full VS Code captures](../experiments/muse-glimmer-1.5/runs/20270102T144342Z-vscode-focused/) ·
[Initial interrupted editor attempt](../experiments/muse-glimmer-1.5/runs/20270102T144001Z-vscode/notes.md)

## Setup and everyday use

Requirements are an Apple Silicon Mac, Xcode Command Line Tools, CMake, Python
3.11 or newer (set `MUSE_PYTHON` if `python3` is older), the Hugging Face CLI
(`hf`), and about 20 GB of free disk space.
VS Code needs Copilot Chat and access to its Custom Endpoint provider. Install
the `code` shell command from the VS Code Command Palette for scripted runs.

```bash
./experiments/muse-glimmer-1.5/muse.sh setup
./experiments/muse-glimmer-1.5/muse.sh start
./experiments/muse-glimmer-1.5/muse.sh editor install
```

Setup builds the pinned llama.cpp source, verifies its source archive, downloads
17.57 GB of weights, verifies both SHA-256 digests, and installs the pinned proxy
dependencies. Local state defaults to `~/llm/muse-glimmer-1.5`. Set
`MUSE_STATE_DIR` to choose another location and `MUSE_PYTHON` to choose the
Python interpreter. The server listens on `127.0.0.1:8015`, and the proxy on
`127.0.0.1:8016`.

In VS Code Chat, select the **Local** harness, then choose **Local Muse** with
**Muse Glimmer 1.5 30B INT4** and **Low** thinking effort. The installer backs up the existing provider file before
merging the Muse provider. It installs the agent in the VS Code profile
prompts folder. Reload an open window to refresh the model picker if needed. [VS Code provider setup](https://code.visualstudio.com/docs/agent-customization/model-providers)

```bash
./experiments/muse-glimmer-1.5/muse.sh status
./experiments/muse-glimmer-1.5/muse.sh logs
./experiments/muse-glimmer-1.5/muse.sh stop
```

## Reproduce the API benchmarks

Stop Muse before benchmarking and leave the machine idle during each run.
The benchmark uses a fresh server for each profile and writes timestamped
evidence beneath `experiments/muse-glimmer-1.5/runs/`.

```bash
./experiments/muse-glimmer-1.5/muse.sh bench
# Run only one profile in a new output directory
./experiments/muse-glimmer-1.5/muse.sh bench /tmp/muse-baseline baseline
```

- **Context scaling** uses exact 1,024 to 28,672 token synthetic Python prompts,
  two requests at each size, 128 generated tokens and temperature 0. It records
  runtime prefill and decode rates, draft acceptance, client time to first
  streamed text, and wall time. The runtime starts with a short warm-up.
- **Prefix reuse** uses two pairs of 8,192-token requests on the same slot. A
  cold request seeds the slot, then the second request enables cache reuse and
  changes the suffix. This tests live slot reuse during one server process.
- **Concurrency** sends one and two simultaneous 4,096-token requests with
  caching disabled. Aggregate output rate divides the group's output tokens
  by elapsed wall time, including prefill.
- **Coding and tools** use the same public fixture and validator as Qwen4.
  Each profile runs three marker reads and three repairs at each of
  `reasoning_effort: none` and `low`. The repair passes only if the submitted
  function meets the six contract checks. The benchmark stores tool events,
  answers and timings for each call.
- **Memory** records system VM counters before and after each profile and
  process RSS and virtual size every five seconds. RSS measures resident
  process pages. Metal allocations have separate accounting on unified memory.

## Reproduce the VS Code measurement

Start the editor stack with a fresh server and keep other clients off its
proxy during capture. The checked-in benchmark extension drives real chat
turns in a VS Code development window. It selects the Muse provider by model ID
and runs a cold marker read, a repair in the same chat, and a repeat marker read
in a fresh chat. It uses the Local chat harness available in VS Code 1.151.1.
[VS Code custom agent reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference)

```bash
MUSE=./experiments/muse-glimmer-1.5/muse.sh
RUN=experiments/muse-glimmer-1.5/runs/$(date -u +%Y%m%dT%H%M%SZ)-vscode
"$MUSE" start
"$MUSE" editor automate "$RUN"
# When vscode-exit.json appears, collect the completed tasks.
"$MUSE" editor collect "$RUN"
```

Each development window uses a copied public fixture with its own agent file
and extension copy. The launcher disables workspace trust prompts for that fixture. The extension records elapsed time around
each real VS Code chat command. The proxy checks marker answers by recording
a boolean exact match. The script runs the same six repair checks against
the edited fixture.

### Run tasks from the Chat view

Use the same terminal for the following commands.

```bash
MUSE=./experiments/muse-glimmer-1.5/muse.sh
RUN=experiments/muse-glimmer-1.5/runs/$(date -u +%Y%m%dT%H%M%SZ)-vscode
"$MUSE" start
"$MUSE" editor prepare "$RUN"
"$MUSE" editor arm "$RUN" marker
```

The script opens a copy of the public coding fixture. Select **Local Muse** in
the VS Code chat and submit the prompt printed by `arm`. After the response,
record the exact marker shown in the UI and pass the elapsed time in seconds
with `--ui-seconds` if you timed the chat from submission to completion.

```bash
"$MUSE" editor capture "$RUN" marker --outcome completed --answer '<observed marker>'
"$MUSE" editor arm "$RUN" repair
# Submit the repair prompt as a follow-up and wait for the fixture edit.
"$MUSE" editor capture "$RUN" repair --outcome completed
"$MUSE" editor arm "$RUN" repeat-marker
# Start a fresh chat with Local Muse and submit the repeated marker prompt.
"$MUSE" editor capture "$RUN" repeat-marker --outcome completed --answer '<observed marker>'
```

The editor script exports proxy request summaries, runtime token counts and
timings, the edited fixture and its validation results. Request and response
capture starts before prompt submission and stores metadata without raw
messages, file contents or request headers. Proxy timings describe individual
model calls. UI elapsed time includes orchestration and tool execution.

## Scope

These are text-only local measurements with one model quantization on one
machine. The synthetic performance tests and fixture correctness checks
sample specific workloads. The Qwen experiments use a different inference
runtime and prompt protocol. VS Code account sign-in and background utility
work depend on the editor configuration.
