#!/usr/bin/env bash
# Does the comparison hold with another sample? The main results at 100k drawn with a
# different sample seed, the workload seed unchanged: ingestion at 1 worker, the final design's
# concurrency on 2 cores, and R4 on its own. About an hour per seed. Resumable.
#
#   scripts/extras/seed_measurement.sh 7
#
# The batch sizes are the 100k sweep's: a sweep chooses between sizes whose times differ by a few
# percent, which another sample of the same size does not change.
set -euo pipefail
cd "$(dirname "$0")/../.."

SEED="${1:?usage: seed_measurement.sh SEED}"
export RELDOC_LEVEL=100k RELDOC_SAMPLE_SEED="$SEED"
SESSION_PREFIX="seed"
source scripts/extras/lib/measure.sh
use_thresholds 100k

docker_check
step 00-build make build

step 10-rebuild-baseline make rebuild
step 11-preflight make preflight
step 14-ingestion make bench-ingest ARGS="--modes --blocks 6"
step 19-verify make verify

step 40-rebuild-optimized make rebuild-optimized
step 41-preflight make preflight ARGS="--optimized"
step 44-settle-optimized make settle ARGS="--optimized"
step 45-analytics-optimized make time ARGS="--optimized --detailed"
step 62-concurrency-2-cores on_cores 2 make bench-concurrency ARGS="--optimized --blocks 4"
step 71-verify make verify

log "finished"
