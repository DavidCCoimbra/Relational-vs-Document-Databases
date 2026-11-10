#!/usr/bin/env bash
# Every level, 1 to 5, one after the other: the whole campaign, days of work. Each level is a step
# of this campaign and keeps its own session and results; run it again after a stop and it goes on
# from the level that did not finish, which goes on from its own step.
#
#   scripts/run_full.sh            # or: make level-full
#   FRESH=1 scripts/run_full.sh    # a new campaign, even after a stop
#   RUN_DRY=1 scripts/run_full.sh  # only prints the levels
#   MAX=2 scripts/run_full.sh      # or: make level-full MAX=2, levels 1 and 2 only
#
# Levels 3 to 5 need the Linux machine: not on Linux, level 3 fails its Docker check, and the
# campaign stops there with levels 1 and 2 done.
set -euo pipefail
cd "$(dirname "$0")/.."

readonly LAST_LEVEL=5
MAX="${MAX:-$LAST_LEVEL}"
[[ "$MAX" =~ ^[1-${LAST_LEVEL}]$ ]] || {
  echo "MAX must be a level from 1 to $LAST_LEVEL, got '$MAX'"
  exit 1
}

SESSION_PREFIX="level-full"
source scripts/lib/measure.sh

every_level() {
  local level
  for level in $(seq 1 "$MAX"); do
    # A stopped level is resumed, never started over: FRESH applies to the campaign, not to it.
    step "level-$level" env FRESH=0 bash scripts/run.sh "$level"
  done
}

plan_steps every_level
every_level
is_dry_run && exit 0
# Only the whole campaign is finished; one that stopped at MAX goes on from there next time.
if ((MAX == LAST_LEVEL)); then
  touch "$SESSION/finished"
  log "finished: every level, each with its results in data/results"
else
  log "stopped after level $MAX, as asked: make level-full goes on from level $((MAX + 1))"
fi
