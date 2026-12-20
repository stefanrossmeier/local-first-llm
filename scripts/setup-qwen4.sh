#!/bin/zsh
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Avoid an implicit runtime upgrade in the middle of a measured experiment.
if ! command -v omlx >/dev/null 2>&1; then
  "$SCRIPT_DIR/setup-omlx.sh"
fi
VERSION="$(omlx --version)"
python3 - "$VERSION" <<'PY'
import re, sys
match = re.search(r'(\d+)\.(\d+)\.(\d+)', sys.argv[1])
if not match or tuple(map(int, match.groups())) < (0, 8, 7):
    raise SystemExit('Qwen4 profile requires oMLX >= 0.8.7. Upgrade using scripts/setup-omlx.sh first.')
PY
"$SCRIPT_DIR/select-model-profile.sh" qwen4-35b-a3b
if [[ ! -x "$REPO_ROOT/copilot-proxy/.venv/bin/uvicorn" ]]; then
  "$SCRIPT_DIR/setup-proxy.sh"
fi
"$SCRIPT_DIR/download-model.sh"
source "$SCRIPT_DIR/common.sh"
python3 "$SCRIPT_DIR/verify-qwen4-model.py" --model-dir "$MODEL_DIR"
"$SCRIPT_DIR/configure-omlx-model.sh"
cat <<MSG
Qwen4 setup complete (oMLX $VERSION).
  ./scripts/start.sh
  ./scripts/run-inference-benchmarks.sh
  ./scripts/run-coding-benchmarks.sh
  ./scripts/install-vscode-model.py --install-agent
See docs/qwen4-35b-a3b-experiment.md for the measured protocol.
MSG
