#!/usr/bin/env bash
# The measurement at a larger level (1m, 10m or full), with only what depends on the data size
#: no network comparison and no 1-core or 4-core points, unless FOUR_CORES=1 adds the
# 4-core point (for the largest level measured). Resumable like the main measurement.
#
#   scripts/extras/level_measurement.sh 1m
#   FOUR_CORES=1 scripts/extras/level_measurement.sh 10m
#
# The level and the batch sizes the sweep chooses travel in the environment of each command, never
# in .env: nothing is left behind when the script stops.
set -euo pipefail
cd "$(dirname "$0")/../.."

LEVEL="${1:?usage: level_measurement.sh 1m|10m|full}"
case "$LEVEL" in 1m | 10m | full) ;; *) echo "not a larger level: $LEVEL"; exit 1 ;; esac
SESSION_PREFIX="level-$LEVEL"
source scripts/extras/lib/measure.sh
export RELDOC_LEVEL="$LEVEL"

docker_check
step 00-build make build

# Thresholds first: the best batch size can change with the data size.
step 01-rebuild-for-thresholds make rebuild
step 02-preflight make preflight
step 03-thresholds make bench-thresholds ARGS="--skip-parse"
use_thresholds "$LEVEL"

# Baseline, from a fresh load
step 10-rebuild-baseline make rebuild
step 11-preflight make preflight
step 12-storage-baseline make storage ARGS="--label baseline"
step 13-plans-baseline make plans ARGS="--label baseline"
step 14-ingestion make bench-ingest
step 15-rebuild-after-ingestion make rebuild
step 16-settle-baseline make settle
step 17-concurrency-baseline make bench-concurrency
step 17b-analytics-baseline make time ARGS="--detailed"
step 18-lost-update make lost-update
step 19-verify make verify

# Each change, measured before and after (index group 3 is retested here)
step 20-indexes make bench-indexes
step 21-indexes-writes make bench-indexes ARGS="--read-share 0 --blocks 6"
step 22-improvements make bench-improvements
step 23-improvements-writes make bench-improvements ARGS="--read-share 0 --blocks 6"
step 24-verify make verify

# The final design from a fresh load, on 2 cores, and on 4 if asked
step 40-rebuild-optimized make rebuild-optimized
step 41-preflight make preflight ARGS="--optimized"
step 42-storage-optimized make storage ARGS="--label optimized"
step 43-plans-optimized make plans ARGS="--label optimized --optimized"
step 44-settle-optimized make settle ARGS="--optimized"
step 45-analytics-optimized make time ARGS="--optimized --detailed"
step 62-concurrency-2-cores on_cores 2 make bench-concurrency ARGS="--optimized --blocks 4"
if [[ "${FOUR_CORES:-0}" == 1 ]]; then
  step 64-concurrency-4-cores on_cores 4 make bench-concurrency ARGS="--optimized --blocks 4"
  step 70-back-to-2-cores on_cores 2 docker compose up --detach --wait mysql mongo redis
fi
step 71-verify make verify

log "finished"
