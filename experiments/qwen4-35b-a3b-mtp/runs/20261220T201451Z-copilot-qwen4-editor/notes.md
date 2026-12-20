# Default Agent editor attempt — task failed

VS Code 1.151.1, Copilot 0.79.0, Qwen4 MLX, Low effort, normal Agent mode.
Public fixture workspace; exact prompt: Read README.md using a workspace tool. Reply with only the exact release marker.

27 tools / 67,889 schema characters; first model call had 27,497 prompt tokens and zero cached tokens. TTFT was 83.03 seconds. File reads succeeded, but the client repeatedly compacted and reread the same README instead of delivering the marker. The displayed context usage reached 84–86%. The run was cancelled after the UI displayed 2m 42s. No correct final marker was delivered. This is a failed editor task even though individual HTTP/model requests completed successfully. It must not be counted as a successful editor benchmark.

The follow-up experiment uses a narrower custom agent while keeping the checkpoint, runtime, MTP, context budget, and Low effort unchanged. This tests a practical configuration, not an isolated tool-count causal effect.
