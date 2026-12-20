#!/bin/zsh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

usage() {
  cat <<'MSG'
Usage: ./scripts/qwen4.sh start|stop|status|logs

  start   Start/restart the tested Qwen4 MTP + SSD-offload setup.
  stop    Stop this repository's server and proxy.
  status  Check whether both endpoints are reachable.
  logs    Follow the server and proxy logs; Ctrl+C closes the log view.

After starting, select in VS Code:
  Agent: Local Qwen4
  Model: Qwen4 35B-A3B MLX
  Effort: Low

Guide: docs/qwen4-quickstart.md
MSG
}

case "${1:-help}" in
  start)
    # Stop before changing settings so the existing server cannot overwrite them.
    "$SCRIPT_DIR/stop.sh"
    "$SCRIPT_DIR/select-model-profile.sh" qwen4-35b-a3b-mtp >/dev/null
    "$SCRIPT_DIR/configure-omlx-model.sh" >/dev/null
    "$SCRIPT_DIR/start.sh"
    cat <<'MSG'

In VS Code, choose Local Qwen4 / Qwen4 35B-A3B MLX / Low.
You can close this terminal; the server stays running in the background.
The first chat loads the model and processes its context, so allow extra time.
Stop when finished: ./scripts/qwen4.sh stop
MSG
    ;;
  stop)
    "$SCRIPT_DIR/stop.sh"
    echo "Repository-managed local model server and proxy stopped."
    ;;
  status)
    exec "$SCRIPT_DIR/status.sh"
    ;;
  logs)
    source "$SCRIPT_DIR/common.sh"
    LOG_FILES=()
    for file in "$RUNTIME_LOG_DIR/omlx.log" "$RUNTIME_LOG_DIR/copilot-proxy.log"; do
      [[ ! -f "$file" ]] || LOG_FILES+=("$file")
    done
    if [[ ${#LOG_FILES[@]} -eq 0 ]]; then
      echo "No logs yet. Start with: ./scripts/qwen4.sh start" >&2
      exit 1
    fi
    exec tail -n 30 -f "${LOG_FILES[@]}"
    ;;
  help|--help|-h)
    usage
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac
