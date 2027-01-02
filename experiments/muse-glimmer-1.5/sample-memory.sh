#!/bin/bash
set -euo pipefail

pid="$1"
out="$2"
printf 'timestamp_utc\trss_kib\tvirtual_size_kib\n' > "$out"
while sample="$(ps -p "$pid" -o rss=,vsz=)" && [[ -n "$sample" ]]; do
    read -r rss virtual_size <<< "$sample"
    printf '%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$rss" "$virtual_size" >> "$out"
    sleep 5
done
