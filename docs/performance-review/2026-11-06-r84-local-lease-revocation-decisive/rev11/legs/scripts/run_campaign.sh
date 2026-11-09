#!/usr/bin/env bash
# Refuse to run: this R83-era loop is NOT a legal r84 campaign runner.
#
# It calls legrun.py directly with no stamp/scenario check, no legs/LEDGER.jsonl append and no
# `r84-leg:` commit.  Using it produces 84 legs that V12 (criteria.json void_conditions_v84[1])
# voids *after the fact* -- the missing ledger commits cannot be back-filled (protocol.md §3.2),
# so the whole campaign would have to be re-run.
#
# The only legal entry point is:
#   python3 legs/scripts/r84_campaign.py            # full 84-leg campaign
#   python3 legs/scripts/r84_campaign.py --closing   # aggregate + evidence + r84-campaign commit
# See also: never use checks/checks.sh (it speaks the R83 CLI and the r84 checker rejects it).
echo "REFUSED: run_campaign.sh is the stale R83 runner and does not write the r84 LEDGER." >&2
echo "Use: python3 legs/scripts/r84_campaign.py [--first N --last M] then --closing." >&2
exit 2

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
