#!/usr/bin/env bash
# Only what a change to the workload mix invalidates: the mixed cells (baseline,
# indexes and improvements with reads, the final design on 2 cores), the plans, and R4 on its own.
# Ingestion, the writes-only runs, storage, durability and the lost update do not run the mix and
# keep their earlier manifests. Resumable like the other sessions.
#
#   scripts/extras/mixed_measurement.sh 100k
#   scripts/extras/mixed_measurement.sh 1m
#
# The level and the batch sizes its sweep chose travel in the environment of each command, never
# in .env. The level's sweep must exist already.
set -euo pipefail
cd "$(dirname "$0")/../.."

LEVEL="${1:?usage: mixed_measurement.sh 100k|1m|10m|full}"
case "$LEVEL" in 100k | 1m | 10m | full) ;; *) echo "not a level: $LEVEL"; exit 1 ;; esac
SESSION_PREFIX="mix-$LEVEL"
source scripts/extras/lib/measure.sh
export RELDOC_LEVEL="$LEVEL"
use_thresholds "$LEVEL"

docker_check
step 00-build make build

# Baseline, from a fresh load
step 10-rebuild-baseline make rebuild
step 11-preflight make preflight
step 13-plans-baseline make plans ARGS="--label baseline"
step 16-settle-baseline make settle
step 17-concurrency-baseline make bench-concurrency
step 17b-analytics-baseline make time ARGS="--detailed"
step 19-verify make verify

# Each change, measured before and after, with reads only (the writes-only runs stand)
step 20-indexes make bench-indexes
step 22-improvements make bench-improvements
step 24-verify make verify

# The final design from a fresh load, on 2 cores
step 40-rebuild-optimized make rebuild-optimized
step 41-preflight make preflight ARGS="--optimized"
step 43-plans-optimized make plans ARGS="--label optimized --optimized"
step 44-settle-optimized make settle ARGS="--optimized"
step 45-analytics-optimized make time ARGS="--optimized --detailed"
step 62-concurrency-2-cores on_cores 2 make bench-concurrency ARGS="--optimized --blocks 4"
step 71-verify make verify

log "finished"
