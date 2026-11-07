#!/usr/bin/env bash
# R75 kill-switch latency check: A vs candidate with PERI_SESSION_VALIDATION_LOCAL=0.
set -euo pipefail
EVID=/Users/kk/code/peri-loom/docs/performance-review/2026-11-06-r75-session-validation-local
LOG=/private/tmp/peri-r75-verify/logs
mkdir -p "$LOG"
index=0
for spec in a1 b1 b2 a2; do
  arm=a
  case "$spec" in b1|b2) arm=b0 ;; esac
  port=$((22600 + index))
  leg="k1-${spec}"
  echo "=== $(date -u +%FT%TZ) $leg arm=$arm port=$port ==="
  bash "$EVID/scripts/run_leg.sh" ks "$leg" "$port" "$arm" > "$LOG/ks-$leg.log" 2>&1
  tail -1 "$LOG/ks-$leg.log"
  index=$((index + 1))
done
echo "kill-switch check complete"
