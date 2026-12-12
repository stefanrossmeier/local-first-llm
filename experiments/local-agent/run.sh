#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"
prerequisites
artifacts
trap logs_on_error EXIT
dc up -d --no-build --pull never --wait --wait-timeout 180 ollama
dc run --rm --no-deps --pull never app python -c 'from rag import settings, check_models, open_index; c=settings(); check_models(c); open_index(c); print("Models and index ready.")'
dc up -d --no-build --pull never --wait --wait-timeout 180 app
url="$(web_ready)"
printf '\nOpen http://%s\nStop with ./stop.sh\n' "${url#http://}"
