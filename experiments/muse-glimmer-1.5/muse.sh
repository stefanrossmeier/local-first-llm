#!/bin/bash
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
STATE="${MUSE_STATE_DIR:-$HOME/llm/muse-glimmer-1.5}"
if [[ "$STATE" != /* ]]; then STATE="$PWD/$STATE"; fi
PYTHON="${MUSE_PYTHON:-python3}"
HOST=127.0.0.1
SERVER_PORT=8015
PROXY_PORT=8016
API="http://$HOST:$SERVER_PORT"
MODEL=Muse-Glimmer-1.5-30B-INT4
MODEL_REPO=meta-models/Muse-Glimmer-1.5-30B-GGUF
MODEL_REV=916bf4e6737f6e99751310a7d4c569f21da516aa
TARGET=Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf
DRAFTER=dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf
LLAMA_REV=e805ea6e42950253a1e01e3eb66f7fb147d5648b
LLAMA_ARCHIVE_SHA=97b87379c8cc8dfd5774186c2b259e420ce7adff41bc38927a2203c7f1f43e55
SOURCE="$STATE/llama.cpp-$LLAMA_REV"
SERVER="$SOURCE/build/bin/llama-server"
VENV="$STATE/proxy-venv"
CONTEXT=65536
SLOTS=2

setup() {
    [[ "$(uname -s -m)" == "Darwin arm64" ]] || { echo "Apple Silicon macOS is required." >&2; return 1; }
    mkdir -p "$STATE/models"
    local archive="$SOURCE.tar.gz"
    if [[ ! -x "$SERVER" ]]; then
        if [[ ! -f "$SOURCE/CMakeLists.txt" ]]; then
            curl -fL --retry 3 "https://codeload.github.com/ggml-org/llama.cpp/tar.gz/$LLAMA_REV" -o "$archive.part"
            printf '%s  %s\n' "$LLAMA_ARCHIVE_SHA" "$archive.part" | shasum -a 256 -c -
            mv "$archive.part" "$archive"
            mkdir -p "$SOURCE"
            tar -xzf "$archive" --strip-components=1 -C "$SOURCE"
        fi
        cmake -S "$SOURCE" -B "$SOURCE/build" -DCMAKE_BUILD_TYPE=Release \
            -DGGML_METAL=ON -DLLAMA_BUILD_UI=OFF -DLLAMA_CURL=OFF \
            -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
        cmake --build "$SOURCE/build" --config Release --target llama-server -j "${MUSE_BUILD_JOBS:-8}"
    fi
    if [[ ! -f "$STATE/models/$TARGET" || ! -f "$STATE/models/$DRAFTER" ]]; then
        "${MUSE_HF:-hf}" download "$MODEL_REPO" "$TARGET" "$DRAFTER" --revision "$MODEL_REV" --local-dir "$STATE/models"
    fi
    verify
    if [[ ! -x "$VENV/bin/python" ]]; then
        "$PYTHON" -m venv "$VENV"
    fi
    "$VENV/bin/python" -m pip install -r "$HERE/proxy-requirements.txt"
}

verify() {
    (
        cd "$STATE/models"
        shasum -a 256 -c "$HERE/checkpoints.sha256"
    )
}

tracked_pid() {
    local service="$1" pid command
    [[ -s "$STATE/$service.pid" ]] || return 1
    read -r pid < "$STATE/$service.pid"
    [[ "$pid" =~ ^[0-9]+$ ]] || return 1
    command="$(ps -p "$pid" -ww -o command=)" || return 1
    case "$service:$command" in
        server:"$SERVER "*|proxy:*" -m uvicorn proxy:app --host $HOST --port $PROXY_PORT") printf '%s\n' "$pid" ;;
        *) return 1 ;;
    esac
}

stop_service() {
    local service="$1" pid
    if pid="$(tracked_pid "$service")"; then
        kill "$pid" 2>/dev/null || true
        for ((i=0; i<100; i++)); do
            if ! tracked_pid "$service" >/dev/null; then break; fi
            sleep 0.1
        done
        if tracked_pid "$service" >/dev/null; then
            echo "Muse $service is still stopping (PID $pid)." >&2
            return 1
        fi
    fi
    rm -f "$STATE/$service.pid"
}

stop() {
    stop_service server
    stop_service proxy
}

health() {
    curl -fsS --noproxy '*' --max-time 2 "$1/health" 2>/dev/null
}

wait_ready() {
    local service="$1" url="$2"
    for ((i=0; i<240; i++)); do
        if health "$url" >/dev/null; then return 0; fi
        if ! kill -0 "$(cat "$STATE/$service.pid")" 2>/dev/null; then break; fi
        sleep 1
    done
    tail -40 "$STATE/$service.log" >&2
    return 1
}

start() {
    local profile="${1:-dflash2}" with_proxy="${2:-editor}"
    local args=(
        --host "$HOST" --port "$SERVER_PORT" --model "$STATE/models/$TARGET" --alias "$MODEL"
        --ctx-size "$CONTEXT" --parallel "$SLOTS" --n-gpu-layers 999 --fit off
        --flash-attn on --cache-type-k f16 --cache-type-v f16 --cache-ram 0
        --jinja --reasoning auto --reasoning-effort low --no-webui
    )
    case "$profile" in
        baseline) ;;
        dflash2) args+=(--model-draft "$STATE/models/$DRAFTER" --spec-type draft-dflash2
            --spec-draft-n-max 7 --n-gpu-layers-draft 999) ;;
        *) echo "Use baseline or dflash2." >&2; return 2 ;;
    esac
    [[ -x "$SERVER" && -f "$STATE/models/$TARGET" ]] || { echo "Run $0 setup first." >&2; return 1; }
    if [[ "$with_proxy" == editor && ! -x "$VENV/bin/python" ]]; then
        echo "Run $0 setup to install the editor proxy." >&2
        return 1
    fi
    if tracked_pid server >/dev/null || tracked_pid proxy >/dev/null; then
        echo "Muse is already running. Use $0 stop before starting another profile." >&2
        return 1
    fi
    for port in "$SERVER_PORT" "$PROXY_PORT"; do
        if nc -z "$HOST" "$port" 2>/dev/null; then
            echo "Port $port is already in use." >&2
            return 1
        fi
    done
    "$PYTHON" "$ROOT/scripts/launch-background.py" --log "$STATE/server.log" -- "$SERVER" "${args[@]}" > "$STATE/server.pid"
    if ! wait_ready server "$API"; then
        stop
        return 1
    fi
    printf '%s\n' "$profile" > "$STATE/profile"
    printf '%s\n' "$SERVER" "${args[@]}" > "$STATE/server-argv.txt"
    if [[ "$with_proxy" == editor ]]; then
        (
            cd "$ROOT/copilot-proxy"
            export COPILOT_PROXY_UPSTREAM="$API" COPILOT_PROXY_LOG_DIR="$STATE/captures"
            export COPILOT_PROXY_LOG_RAW=0 COPILOT_PROXY_PREVIEW_CHARS=0
            export COPILOT_PROXY_EXPECTED_TEXT=LOCAL-QWEN4-READY-731
            "$PYTHON" "$ROOT/scripts/launch-background.py" --log "$STATE/proxy.log" -- \
                "$VENV/bin/python" -m uvicorn proxy:app --host "$HOST" --port "$PROXY_PORT"
        ) > "$STATE/proxy.pid"
        if ! wait_ready proxy "http://$HOST:$PROXY_PORT"; then
            stop
            return 1
        fi
    fi
    echo "Muse $profile ready at $API ($with_proxy)."
}

metadata() {
    local out="$1"
    {
        date -u +%FT%TZ
        sysctl -n machdep.cpu.brand_string hw.memsize
        sw_vers
        uname -m
        sysctl vm.swapusage
    } > "$out/environment.txt"
    {
        printf 'model=%s\nmodel_repo=%s\nmodel_revision=%s\nllama_revision=%s\n' \
            "$MODEL" "$MODEL_REPO" "$MODEL_REV" "$LLAMA_REV"
        printf 'profile=%s\nslots=%s\ncontext_per_slot=%s\n' "$(cat "$STATE/profile")" "$SLOTS" "$((CONTEXT / SLOTS))"
        sed "s|$HOME|~|g" "$STATE/server-argv.txt"
    } > "$out/runtime.txt"
    curl -fsS --noproxy '*' "$API/v1/models" > "$out/models.json"
}

bench() {
    local out="${1:-$HERE/runs/$(date -u +%Y%m%dT%H%M%SZ)-api}" profile dir sampler result=0
    shift || true
    local profiles="${1:-baseline dflash2}"
    if tracked_pid server >/dev/null || tracked_pid proxy >/dev/null; then
        echo "Stop the Muse editor stack before starting benchmarks." >&2
        return 1
    fi
    mkdir -p "$(dirname "$out")"
    mkdir "$out"
    verify > "$out/checkpoint-verification.txt"
    trap 'stop' EXIT
    for profile in $profiles; do
        dir="$out/$profile"
        mkdir "$dir"
        start "$profile" api
        metadata "$dir"
        "$HERE/sample-memory.sh" "$(cat "$STATE/server.pid")" "$dir/process-memory.tsv" &
        sampler=$!
        vm_stat > "$dir/vm-stat-before.txt"
        "$PYTHON" "$HERE/benchmark.py" --url "$API" --out "$dir" || result=1
        "$PYTHON" "$ROOT/scripts/benchmark-coding.py" --base-url "$API" --model "$MODEL" \
            --out "$dir" --efforts none,low --max-tokens 1024 || result=1
        vm_stat > "$dir/vm-stat-after.txt"
        sed "s|$HOME|~|g" "$STATE/server.log" | \
            awk '/Metal|GPU|draft|speculative|model size|n_ctx|KV buffer|compute buffer|RSS|error/' \
            > "$dir/runtime-events.txt"
        stop
        wait "$sampler"
    done
    trap - EXIT
    echo "API evidence: $out"
    return "$result"
}

case "${1:-help}" in
    setup) setup ;;
    verify) verify ;;
    start) start "${2:-dflash2}" ;;
    stop) stop ;;
    status)
        if health "$API" >/dev/null; then echo "Server OK at $API"; else echo "Server down"; fi
        if health "http://$HOST:$PROXY_PORT" >/dev/null; then echo "Editor proxy OK at http://$HOST:$PROXY_PORT"; else echo "Editor proxy down"; fi ;;
    logs) tail -f "$STATE/server.log" "$STATE/proxy.log" ;;
    bench) bench "${@:2}" ;;
    editor) shift; "$PYTHON" "$HERE/editor.py" --state "$STATE" "$@" ;;
    help|-h|--help)
        echo "Usage: $0 {setup|verify|start [baseline|dflash2]|stop|status|logs|bench [RUN_DIR [PROFILE]]|editor ...}" ;;
    *) echo "Unknown command: $1" >&2; exit 2 ;;
esac
