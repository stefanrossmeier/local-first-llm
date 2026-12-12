#!/usr/bin/env bash
# Repeatable checks; no host Python, uv, curl or jq required.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"
prerequisites
artifacts
for script in "$ROOT"/*.sh; do bash -n "$script"; done
case "${1:-unit}" in
  unit)
    dc run --rm --no-deps --pull never app python -X pycache_prefix=/tmp/pycache -m compileall -q app.py agent.py rag.py tests
    dc run --rm --no-deps --pull never app python -m unittest discover -s tests -v
    ;;
  smoke)
    dc up -d --no-build --pull never --wait --wait-timeout 180 ollama
    dc run --rm --no-deps --pull never -e REAL_MODELS=1 app python -m unittest discover -s tests -v
    ;;
  offline)
    dc up -d --no-build --pull never --wait --wait-timeout 180 ollama app
    network_id=local-first-llm-agent_runtime
    web_ready; printf '\n'
    dc exec -T app bash -c 'test -z "$(ip -4 route show default)$(ip -6 route show default)"'
    [ "$(docker network inspect "$network_id" --format '{{.Internal}}')" = true ] || fail 'Runtime network is not internal.'
    dc exec -T app python -c 'import socket; s=socket.socket(); s.settimeout(3)
try:
 s.connect(("1.1.1.1", 443))
except OSError:
 print("External TCP egress blocked.")
else:
 raise SystemExit("FAIL: external TCP egress available")
finally:
 s.close()
try:
 socket.getaddrinfo("example.com", 443)
except OSError:
 print("External DNS forwarding blocked.")
else:
 raise SystemExit("FAIL: external DNS forwarding available")'
    dc exec -T app python -c 'import urllib.request; print(urllib.request.urlopen("http://127.0.0.1:8501/_stcore/health", timeout=3).read().decode())'
    dc run --rm --no-deps --pull never -e REAL_MODELS=1 app python -m unittest discover -s tests -v
    ;;
  *) fail 'Usage: ./test.sh [unit|smoke|offline]';;
esac
