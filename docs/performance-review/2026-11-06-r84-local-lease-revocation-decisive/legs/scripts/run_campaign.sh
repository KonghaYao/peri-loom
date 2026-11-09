#!/usr/bin/env bash
# r84 performance campaign: run the frozen leg plan serially, one fresh stack per leg.
#
# Usage:
#   bash legs/scripts/run_campaign.sh            # full frozen plan
#   bash legs/scripts/run_campaign.sh 3 12       # only plan lines 3..12 (1-based, header excluded)
#
# Every leg: resource gate -> legrun.py (fresh run dir + fresh volume + re-seed + warm-up
# outside the metrics window + timed pass + before/after snapshots + clean SIGTERM stop),
# then a >= 2 s gap before the next leg.
set -uo pipefail

WT=/private/tmp/r84-construction/wt
D="$WT/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
SCRIPTS="$D/legs/scripts"
LOG=/private/tmp/r84-stageA-exec/perf/logs/campaign.log
mkdir -p /private/tmp/r84-stageA-exec/perf/logs
ulimit -n 92160
cd "$WT" || exit 1

FIRST="${1:-1}"
LAST="${2:-0}"
python3 "$SCRIPTS/plan.py" >/dev/null || exit 1

index=0
while IFS='|' read -r scenario protocol arm round leg_index port rerun_index; do
  case "$scenario" in \#*|"") continue ;; esac
  index=$((index + 1))
  if [ "$index" -lt "$FIRST" ]; then continue; fi
  if [ "$LAST" -gt 0 ] && [ "$index" -gt "$LAST" ]; then break; fi

  gate=$(python3 "$SCRIPTS/resource_check.py")
  gate_rc=$?
  echo "$(date -u +%FT%TZ) leg#$index $scenario $protocol $arm r$round k$leg_index port=$port resource=$gate" >> "$LOG"
  if [ "$gate_rc" -ne 0 ]; then
    echo "$(date -u +%FT%TZ) RESOURCE_GATE_FAILED $gate" >> "$LOG"
    echo "RESOURCE_GATE_FAILED $gate" >&2
    exit 3
  fi

  python3 "$SCRIPTS/legrun.py" \
    --scenario "$scenario" --protocol "$protocol" --arm "$arm" \
    --round "$round" --leg-index "$leg_index" --port "$port" \
    --rerun-index "$rerun_index" 2>&1 | tee -a "$LOG"
  rc=${PIPESTATUS[0]}
  echo "$(date -u +%FT%TZ) leg#$index rc=$rc" >> "$LOG"
  sleep 2
done < "$D/legs/plan.txt"

echo "$(date -u +%FT%TZ) campaign segment finished (first=$FIRST last=$LAST)" >> "$LOG"
