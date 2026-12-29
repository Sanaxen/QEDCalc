#!/usr/bin/env bash
set -uo pipefail
script="${1:-}"
log="${2:-}"
seconds="${3:-}"
case "$script" in output/vp05_stage5_s_generic_lp_audit/sector*.sing) ;; *) exit 2;; esac
case "$log" in output/vp05_stage5_s_generic_lp_audit/sector*.log) ;; *) exit 2;; esac
[[ "$seconds" =~ ^[0-9]+$ ]] && (( seconds >= 1 && seconds <= 43200 )) || exit 2
[[ -f "$script" && ! -e "$log" ]] || exit 2
disk_ok() {
    local avail
    avail=$(df -B1 --output=avail . | tail -n 1 | tr -d '[:space:]')
    [[ "$avail" =~ ^[0-9]+$ ]] && (( avail >= 50000000000 ))
}
disk_ok || { echo VP05_LP_DISK_RESERVE; exit 126; }
ulimit -v 2097152 || exit 1
timeout --signal=TERM --kill-after=10s "${seconds}s" Singular -q "$script" > "$log" 2>&1 &
pid=$!
cleanup() { kill -TERM "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; }
trap 'cleanup; exit 130' INT TERM HUP
while kill -0 "$pid" 2>/dev/null; do
    if ! disk_ok; then
        echo VP05_LP_DISK_RESERVE
        cleanup
        cat "$log"
        exit 126
    fi
    sleep 1
done
wait "$pid"
rc=$?
cat "$log"
echo "VP05_S_GENERIC_LP_EXIT $rc"
(( rc == 0 )) || exit "$rc"
if grep -Eq '^[[:space:]]*\?|VP05_LP_INVALID' "$log"; then exit 1; fi
grep -qx 'VP05_LP_COMPLETE' "$log" || exit 1
