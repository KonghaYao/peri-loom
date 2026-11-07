#!/usr/bin/env bash
# R75 main campaign: run pairs <first>..<last> in A/B/B/A order.
set -euo pipefail
first=${1:?first pair}
last=${2:?last pair}
EVID=/Users/kk/code/peri-loom/docs/performance-review/2026-11-06-r75-session-validation-local
LOG=/private/tmp/peri-r75-verify/logs
mkdir -p "$LOG"

for pair in $(seq "$first" "$last"); do
  index=0
  for suffix in a1 b1 b2 a2; do
    arm=a
    case "$suffix" in b1|b2) arm=b ;; esac
    port=$((22200 + (pair - 1) * 4 + index))
    leg="p${pair}-${suffix}"
    echo "=== $(date -u +%FT%TZ) $leg arm=$arm port=$port ==="
    bash "$EVID/scripts/run_leg.sh" main "$leg" "$port" "$arm" > "$LOG/main-$leg.log" 2>&1
    tail -1 "$LOG/main-$leg.log"
    index=$((index + 1))
  done
done
echo "main campaign $first..$last complete"
