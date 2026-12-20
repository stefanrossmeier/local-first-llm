#!/bin/zsh
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# Prerequisite: setup-qwen4.sh. Existing prefix caches are deliberately retained.
# No editor traffic during these runs: it would contaminate latency/cache data.
"$SCRIPT_DIR/select-model-profile.sh" qwen4-35b-a3b
source "$SCRIPT_DIR/common.sh"
python3 "$SCRIPT_DIR/verify-qwen4-model.py" --model-dir "$MODEL_DIR" \
  --out "$REPO_ROOT/experiments/qwen4-35b-a3b/checkpoint-verification.json"
for profile in qwen4-35b-a3b qwen4-35b-a3b-mtp; do
  "$SCRIPT_DIR/select-model-profile.sh" "$profile"
  "$SCRIPT_DIR/configure-omlx-model.sh"
  "$SCRIPT_DIR/start.sh"
  RUN_ROOT="$REPO_ROOT/experiments/$profile/runs/$(date -u +%Y%m%dT%H%M%SZ)"
  "$SCRIPT_DIR/run-inference-benchmarks.sh" "$RUN_ROOT-inference"
  "$SCRIPT_DIR/run-coding-benchmarks.sh" "$RUN_ROOT-coding"
  RUN_ROOT="$RUN_ROOT" RUNTIME_LOG_DIR="$RUNTIME_LOG_DIR" python3 - <<'PYLOG'
import os, re
from pathlib import Path
run_prefix = os.environ['RUN_ROOT']
log = Path(os.environ['RUNTIME_LOG_DIR']) / 'omlx.log'
lines = log.read_text(errors='replace').splitlines()
selected = [line.replace(str(Path.home()), '~') for line in lines if re.search('PLE |Qwen4|MTP|hyper-connection|Loaded model:|Memory guard tier:|memory pressure|pressure cache|memory enforcer|Metal cap', line)]
for suffix in ('-inference', '-coding'):
    (Path(run_prefix + suffix) / 'runtime-events.txt').write_text('\n'.join(selected) + '\n')
PYLOG
done
cat <<'MSG'
Baseline and MTP experiments finished. The MTP profile is currently active.
Compare the timestamped evidence before choosing the everyday profile.
Install the editor model with scripts/install-vscode-model.py --install-agent, then measure
actual Copilot traffic separately with scripts/copilot-experiment.sh.
MSG
