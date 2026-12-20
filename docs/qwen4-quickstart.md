# Start and stop Qwen4 in VS Code

The model and VS Code profile are already installed on the measured Mac.
For everyday use, open Terminal and run:

```bash
cd ~/repos/public-ai-github/local-first-llm
./scripts/qwen4.sh start
```

This starts the model server and its local proxy in the background, using the
tested Qwen4 MTP profile. You can close Terminal afterwards. Starting again
restarts this repository's stack. No downloads or benchmarks run at startup.

In VS Code Chat, select:

- **Agent:** Local Qwen4
- **Model:** Qwen4 35B-A3B MLX
- **Thinking effort:** Low

Use the Local Qwen4 agent: the normal Agent's larger tool set caused repeated
context compaction in our test. The first request loads the model and processes
its context; allow roughly half a minute or more. Warm turns are faster.

When finished:

```bash
./scripts/qwen4.sh stop
```

This stops both background processes and releases their model memory. It keeps
the downloaded model and saved caches for next time.

Useful commands, from the same repository folder:

| Command | What it does |
|---|---|
| `./scripts/qwen4.sh status` | Shows `OK` or `DOWN` for the server and proxy |
| `./scripts/qwen4.sh logs` | Shows live logs; Ctrl+C closes the log view only |
| `./scripts/qwen4.sh --help` | Prints the commands and VS Code selections |

If the model or agent is missing from VS Code, reinstall its configuration:

```bash
./scripts/install-vscode-model.py --install-agent
```

For installation on a new Mac, run `./scripts/setup-qwen4.sh` first. That is a
one-time setup, including the large model download. See the
[experiment report](qwen4-35b-a3b-experiment.md) for measurements and details.

The model runs locally. A completely network-disconnected VS Code workflow
has not yet been validated; switching from a cloud model is manual.
