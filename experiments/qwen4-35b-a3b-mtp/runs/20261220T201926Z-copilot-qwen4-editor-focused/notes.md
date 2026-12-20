# Actual VS Code Qwen4 focused-agent experiment

VS Code 1.151.1, built-in Copilot 0.79.0; public fixture workspace; Qwen4 35B-A3B MLX; Low reasoning; MTP and PLE SSD enabled. Selected user agent: Local Qwen4, defined in agent.md. The normal Agent and global tool toggles were not changed.

## Tasks and observed outcomes

1. Fresh chat, cold prefix: "Read README.md using a workspace tool. Reply with only the exact release marker." Correct marker delivered after a file-read tool round trip. VS Code reported 31s (rounded UI duration), two model calls.
2. Same chat: "Read src/normalize.py using a workspace tool. Explain the bug and show the corrected function that meets README.md. Do not edit any files." Correct diagnosis and order-preserving fixes returned after a file-read round trip. VS Code reported 8s, two model calls. The main proposed function was transcribed from the UI Accessible View and passed all six checks; see editor-proposed-fix.py and editor-fix-validation.json. The original source was not edited.
3. Fresh chat, warm server: repeated task 1. Correct marker delivered; the agent first located README and then read it. VS Code reported 9s, three model calls.

## Interpretation

The profile advertised 11 tools / 12,886 schema characters, versus 27 / 67,889 in the failed default-Agent capture. Cold first prompt fell from 27,497 to 9,663 tokens. Context-window UI usage was 31–32%, and no compaction loop occurred. First chat waits for prefill; the warm follow-up/new chat were interactive.

UI durations above are rounded values shown by VS Code, not high-resolution stopwatch measurements. Proxy model-call times exclude tool execution and rendering and remain in copilot-summary.json. The agent instructions and tool set changed together, so this is a practical profile comparison rather than an isolated causal tool-count experiment. Existing SSD prefix caches were preserved, but the focused profile's first request reported zero cached tokens.
