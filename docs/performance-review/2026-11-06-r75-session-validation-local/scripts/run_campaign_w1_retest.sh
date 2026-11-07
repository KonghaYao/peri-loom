#!/usr/bin/env bash
# R75 W1 retest: 2 rounds x A/B/B/A, W1.insert only.
set -euo pipefail
EVID=/Users/kk/code/peri-loom/docs/performance-review/2026-11-06-r75-session-validation-local
LOG=/private/tmp/peri-r75-verify/logs
mkdir -p "$LOG"
for round in 1 2; do
  index=0
  for suffix in a1 b1 b2 a2; do
    arm=a
    case "$suffix" in b1|b2) arm=b ;; esac
    port=$((22500 + (round - 1) * 4 + index))
    leg="r${round}-${suffix}"
    echo "=== $(date -u +%FT%TZ) w1ret $leg arm=$arm port=$port ==="
    bash "$EVID/scripts/run_leg.sh" w1 "$leg" "$port" "$arm" > "$LOG/w1ret-$leg.log" 2>&1
    tail -1 "$LOG/w1ret-$leg.log"
    index=$((index + 1))
  done
done
echo "w1 retest complete"
