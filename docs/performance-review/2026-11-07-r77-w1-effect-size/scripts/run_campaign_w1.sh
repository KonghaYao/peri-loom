#!/usr/bin/env bash
# R77: run the 120-leg W1 campaign in the frozen block order.
#
# Usage:
#   run_campaign_w1.sh [--start-block N] [--end-block N] [--start-port P] [--dry-run]
#
# The script is resume-safe: a leg whose directory contains a valid
# leg-validity.json is skipped; an existing but invalid leg stops the campaign
# (the operator must move it to leg-void-*/ and re-run that leg, per criteria).
set -euo pipefail

EVID=$(cd "$(dirname "$0")/.." && pwd)
BO=$EVID/r77-block-order.json
RUN=$EVID/scripts/run_leg_w1.sh

start_block=1; end_block=20; start_port=19600; dry=0
while [ $# -gt 0 ]; do
  case "$1" in
    --start-block) start_block=${2:?}; shift 2 ;;
    --end-block) end_block=${2:?}; shift 2 ;;
    --start-port) start_port=${2:?}; shift 2 ;;
    --dry-run) dry=1; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

plan=$(mktemp /tmp/r77-plan.XXXXXX)
trap 'rm -f "$plan"' EXIT
python3 - "$BO" "$start_block" "$end_block" > "$plan" <<'PY'
import json
import sys

blocks = json.load(open(sys.argv[1], encoding="utf-8"))
start = int(sys.argv[2])
end = int(sys.argv[3])
for block in blocks:
    number = int(block["block"][3:])
    if not (start <= number <= end):
        continue
    for leg in block["legs"]:
        print("%s %s %s %s" % (block["block"], leg["leg"], leg["arm"], leg["order"]))
PY

index=0
skipped=0
ran=0
while read -r block leg arm order; do
  index=$((index + 1))
  port=$((start_port + index - 1))
  legdir="$EVID/legs/$block/$leg"
  if [ -d "$legdir" ]; then
    if [ -f "$legdir/leg-validity.json" ] && python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1]))['valid'] else 1)" "$legdir/leg-validity.json"; then
      echo "skip (valid): $leg"
      skipped=$((skipped + 1))
      continue
    fi
    echo "existing leg is not valid, refusing to overwrite: $legdir" >&2
    echo "move it to leg-void-* and re-run this leg" >&2
    exit 3
  fi
  if [ "$dry" = 1 ]; then
    echo "would run: block=$block leg=$leg arm=$arm order=$order port=$port"
    continue
  fi
  echo "=== $block $leg arm=$arm order=$order port=$port ==="
  bash "$RUN" --arm "$arm" --leg-id "$leg" --port "$port" --block "$block" --order "$order"
  ran=$((ran + 1))
  if ! python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1]))['valid'] else 1)" "$legdir/leg-validity.json"; then
    echo "INVALID leg: $legdir (see leg-validity.json)" >&2
    exit 4
  fi
done < "$plan"

echo "campaign segment done: scheduled=$index ran=$ran skipped=$skipped blocks=$start_block..$end_block"
