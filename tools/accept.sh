#!/usr/bin/env bash
# First-entry test. No install, network, branch change or dependency repair.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
log=$(mktemp -d build/accept-XXXXXX)
echo "Local logs: $log"
{
    date -u
    git status -sb
    git rev-parse HEAD
    for p in .venv/bin/python .venv-bpy/bin/python; do
        if [[ -x $p ]]; then
            "$p" -I -V
        else
            echo "Unavailable: $p"
        fi
    done
    for stamp in build/cloud-install-*/status; do
        [[ -f $stamp ]] || continue
        echo "Setup record: $stamp"
        cat "$stamp"
        if [[ -r /proc/sys/kernel/random/boot_id && -f ${stamp%/*}/boot.sha256 ]]; then
            if sha256sum --status -c "${stamp%/*}/boot.sha256"; then
                echo 'Setup recorded during this OS boot'
            else
                echo 'Record inherited from another OS boot'
            fi
        fi
    done
} | tee "$log/initial.txt"

check_stage() {
    local name=$1 code=0
    shift
    "$@" >"$log/$name.log" 2>&1 || code=$?
    printf '%s exit=%s\n' "$name" "$code" | tee -a "$log/status.txt"
    if ((code)); then
        tail -n 15 "$log/$name.log" >&2
        return "$code"
    fi
}

py=.venv-bpy/bin/python
failed=0
check_stage gis .venv/bin/python -I tools/geo_check.py || failed=1
if check_stage north env WIDTH=320 SAMPLES=2 bash tools/check.sh --lts; then
    run=$(awk '$1=="Verified" {print $2}' "$log/north.log")
    [[ "$run" =~ ^build/gulou/run-[[:alnum:]]{6}$ && -d "$run" ]]
    echo "North output: $run" | tee -a "$log/status.txt"
    for stage in probe exchange north_audit texture_check; do
        check_stage "$stage" "$py" -I "tools/$stage.py" -- "$run" || failed=1
    done
else
    echo "No verified build. Dependent checks not run." | tee -a "$log/status.txt"
    failed=1
fi
exit "$failed"
