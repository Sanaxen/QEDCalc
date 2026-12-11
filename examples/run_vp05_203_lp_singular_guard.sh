#!/usr/bin/env bash
set -uo pipefail
label="${1:-}"
case "$label" in 7|generic) ;; *) exit 2;; esac
root=output/vp05_stage5_203_lp_singular_retry2
log="$root/singular_${label}_$(date +%s%N).log"
floor=50000000000
disk_ok() {
  local avail
  avail=$(df -B1 --output=avail . | tail -n 1 | tr -d '[:space:]')
  [[ "$avail" =~ ^[0-9]+$ ]] && (( avail >= floor ))
}
disk_ok || { echo VP05_LP_DISK_RESERVE; exit 126; }
ulimit -v 2097152 || exit 1
echo "VP05_LP_SINGULAR_LOG $log"
timeout --signal=TERM --kill-after=10s 1800s Singular -q "$root/critical_$label.sing" > "$log" 2>&1 &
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
echo "VP05_LP_SINGULAR_EXIT $rc"
(( rc == 0 )) || exit "$rc"
if grep -Eq '^[[:space:]]*\?|VP05_LP_INVALID' "$log"; then exit 1; fi
grep -qx 'VP05_LP_SINGULAR_COMPLETE' "$log" || exit 1
grep -A1 '^VP05_LP_PROJECTOR_NONZERO$' "$log" | grep -qx '0' || exit 1
echo "VP05_LP_SINGULAR_AUDIT_PASS $label"
