#!/usr/bin/env bash
# One level of the measurements, from the class demo (1) to the research campaign (6). Each level
# answers its own question and runs on its own; run it again and it continues where it stopped.
#
#   scripts/run.sh 1             # or: make level-1
#   scripts/run.sh 1 --realtime  # or: make level-1 REALTIME=1, with Grafana to watch it live
#   RUN_DRY=1 scripts/run.sh 3   # only prints the steps
#
#   1  Class, minutes: build, verify, time every query and write, optimize, time again
#   2  Assignment, about an hour: plans, storage, concurrency and the cost on writes, before
#      and after
#   3  Fair method, Linux: the same with a quiet machine, settling, more blocks, the database's
#      CPU and the lost update
#   4  Each engine at its best, Linux: batch sizes, parallel loads, bulk loads, index builds
#   5  Robustness, Linux: another sample seed, drift and cold cache, durability, cores, network
#   6  Scale, Linux: the fair method at 1M, 10M and full
set -euo pipefail
cd "$(dirname "$0")/.."

LEVEL_NUMBER="${1:?usage: scripts/run.sh 1|2|3|4|5|6 [--realtime]}"
REALTIME="${2:-}"
SESSION_PREFIX="level-$LEVEL_NUMBER"
source scripts/lib/measure.sh

# Watching live costs the databases CPU (the exporters ask them for their state every few
# seconds), so it is for the levels that only show how things work, and every report says so.
if [[ "$REALTIME" == --realtime ]]; then
  if ((LEVEL_NUMBER > 2)); then
    echo "real-time monitoring uses the databases' CPU; levels 3 to 6 measure without it"
    exit 1
  fi
  export RELDOC_MONITORING=true
  if [[ "${RUN_DRY:-0}" != 1 ]]; then
    make up-obs
    echo "watch it live at http://localhost:${GRAFANA_HOST_PORT:-3000} (make down-obs to stop)"
  fi
fi
CONCURRENCY_METRICS="$([[ "$REALTIME" == --realtime ]] && echo " --metrics" || true)"

# Few client counts and short runs: enough for the before and after, in about an hour.
ASSIGNMENT_CONCURRENCY="--clients 1 4 16 --duration 20"

level_1() {
  step 01-rebuild make rebuild
  step 02-time make time
  step 03-optimize make optimize
  step 04-time-optimized make time ARGS="--optimized"
}

level_2() {
  step 01-rebuild make rebuild
  step 02-load-five-times make load ROUNDS=5
  step 03-verify make verify

  step 10-storage-baseline make storage ARGS="--label baseline"
  step 11-plans-baseline make plans ARGS="--label baseline"
  step 12-time-baseline make time
  step 13-concurrency-baseline make bench-concurrency ARGS="$ASSIGNMENT_CONCURRENCY$CONCURRENCY_METRICS"

  step 20-indexes make bench-indexes
  step 21-indexes-writes make bench-indexes ARGS="--read-share 0"
  step 22-improvements make bench-improvements
  step 23-improvements-writes make bench-improvements ARGS="--read-share 0"

  step 30-optimize make optimize
  step 31-storage-optimized make storage ARGS="--label optimized"
  step 32-plans-optimized make plans ARGS="--label optimized --optimized"
  step 33-time-optimized make time ARGS="--optimized"
  step 34-concurrency-optimized make bench-concurrency \
    ARGS="$ASSIGNMENT_CONCURRENCY --optimized$CONCURRENCY_METRICS"
  step 40-verify make verify
}

case "$LEVEL_NUMBER" in
  1) level_1 ;;
  2) level_2 ;;
  3 | 4 | 5 | 6)
    source scripts/extras/levels.sh
    "level_$LEVEL_NUMBER"
    ;;
  *)
    echo "no level $LEVEL_NUMBER: choose 1 to 6"
    exit 1
    ;;
esac
step 98-summary make summary ARGS="--out data/results/level-$LEVEL_NUMBER.md"
step 99-figures make figures ARGS="--out data/results/level-$LEVEL_NUMBER-figures"
if [[ "${RUN_DRY:-0}" != 1 ]]; then
  cat "data/results/level-$LEVEL_NUMBER.md"
  log "finished: the results are in data/results/level-$LEVEL_NUMBER.md"
fi
