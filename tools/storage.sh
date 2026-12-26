#!/usr/bin/env bash
# Read-only capacity guard for the Linux Cloud build tree.
set -euo pipefail
cd "$(dirname "$0")/.."
used=0
if [[ -d build ]]; then
    used=$(du -sk build | cut -f1)
    if [[ ${1:-} == --list ]]; then
        du -h --max-depth=2 build | sort -h
    fi
fi
free=$(df -Pk . | awk 'NR==2 {print $4}')
echo "Build $((used/1024)) MiB, disk free $((free/1024)) MiB"
if ((used >= 5*1024*1024 || free < 2*1024*1024)); then
    echo "Review build storage before starting another job. See README.md." >&2
    exit 1
fi
