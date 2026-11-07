#!/usr/bin/env bash
# R77: drive the 120-leg W1 campaign block by block and refresh legs/progress.json
# after every block. This is a thin wrapper around the frozen scripts/run_campaign_w1.sh;
# it changes no measurement parameter. Ports stay identical to a single full run
# (block N starts at 19600 + (N-1)*6) so a resumed campaign reuses the same ordering.
#
# Usage: run_all_blocks_r77.sh [--from-block N] [--to-block N]
#
# Exit codes: 0 = every requested block complete; otherwise the campaign script's
# code (2 argument/conflict, 3 existing invalid leg, 4 invalid leg just measured).
set -uo pipefail

EVID=$(cd "$(dirname "$0")/.." && pwd)
CAMPAIGN=$EVID/scripts/run_campaign_w1.sh
PROGRESS=$EVID/scripts/r77_progress.py

from_block=1
to_block=20
while [ $# -gt 0 ]; do
  case "$1" in
    --from-block) from_block=${2:?}; shift 2 ;;
    --to-block) to_block=${2:?}; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

for number in $(seq "$from_block" "$to_block"); do
  if python3 "$PROGRESS" "$EVID" --block "$number" >/dev/null 2>&1; then
    echo "block $number already complete"
    python3 "$PROGRESS" "$EVID" --write
    continue
  fi
  start_port=$((19600 + (number - 1) * 6))
  echo "=== block $number start_port=$start_port $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
  bash "$CAMPAIGN" --start-block "$number" --end-block "$number" --start-port "$start_port"
  rc=$?
  python3 "$PROGRESS" "$EVID" --write
  if [ "$rc" -ne 0 ]; then
    echo "BLOCK $number STOPPED rc=$rc $(date -u +%Y-%m-%dT%H:%M:%SZ)" >&2
    exit "$rc"
  fi
done

python3 "$PROGRESS" "$EVID" --write
echo "campaign segment done $(date -u +%Y-%m-%dT%H:%M:%SZ)"
