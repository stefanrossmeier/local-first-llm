#!/bin/zsh
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/common.sh"
OUT="${1:-$REPO_ROOT/experiments/${MODEL_PROFILE:-custom}/runs/$(date -u +%Y%m%dT%H%M%SZ)-coding}"
mkdir -p "$OUT"
python3 "$SCRIPT_DIR/capture-runtime.py" > "$OUT/runtime.json"
MODEL_ID="$MODEL_ID" HF_MODEL="$HF_MODEL" HF_MODEL_REVISION="$HF_MODEL_REVISION" MODEL_PROFILE="${MODEL_PROFILE:-}" python3 - <<'PY' > "$OUT/model.json"
import json, os
from pathlib import Path
data = json.loads((Path.home() / '.omlx/model_settings.json').read_text())
model = os.environ['MODEL_ID']
print(json.dumps({'model': model, 'hf_model': os.environ['HF_MODEL'], 'revision': os.environ['HF_MODEL_REVISION'], 'profile': os.environ['MODEL_PROFILE'], 'settings': data.get('models', {}).get(model, {})}, indent=2))
PY
exec python3 "$SCRIPT_DIR/benchmark-coding.py" \
  --base-url "http://${PROXY_HOST}:${PROXY_PORT}" --model "$MODEL_ID" --out "$OUT" "${@:2}"
