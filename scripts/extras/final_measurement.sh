#!/usr/bin/env bash
# The whole measurement on the Linux machine. Safe to run again: finished steps are
# skipped. Stops at the first failure, and every step's output is in the session's folder.
set -euo pipefail
cd "$(dirname "$0")/../.."

source scripts/extras/lib/measure.sh
export RELDOC_LEVEL=100k

host_network() {
  local compose=(docker compose -f compose.yaml -f docker/extras/compose.host-network.yaml)
  "${compose[@]}" up --detach --wait mysql mongo
  "${compose[@]}" run --rm bench reldoc bench-concurrency --clients 1 8 --duration 30 --blocks 2
  docker compose up --detach --wait mysql mongo redis
}

bridge_network() {
  make bench-concurrency ARGS="--clients 1 8 --duration 30 --blocks 2"
}

# The final design from a fresh load, on 1, 2 and 4 cores, with 4 blocks per cell: these are
# the numbers the conclusions rest on, so they get a robust median and a spread. Also alone: `scale`.
final_design_on_cores() {
  step 40-rebuild-optimized make rebuild-optimized
  step 41-preflight make preflight ARGS="--optimized"
  step 42-storage-optimized make storage ARGS="--label optimized"
  step 43-plans-optimized make plans ARGS="--label optimized --optimized"
  step 44-settle-optimized make settle ARGS="--optimized"
  step 45-analytics-optimized make time ARGS="--optimized --detailed"
  for count in 2 1 4; do
    step "6${count}-concurrency-${count}-cores" \
      on_cores "$count" make bench-concurrency ARGS="--optimized --blocks 4"
  done
  step 70-back-to-2-cores on_cores 2 docker compose up --detach --wait mysql mongo redis
  step 71-verify make verify
}

docker_check
step 00-build make build

if [[ "${1:-all}" == "scale" ]]; then
  final_design_on_cores
  log "finished"
  exit 0
fi

# Thresholds first: what they choose is used by everything after them.
step 01-rebuild-for-thresholds make rebuild
step 02-preflight make preflight
step 03-thresholds make bench-thresholds ARGS="--skip-parse"
use_thresholds 100k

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

# Each change, measured before and after
step 20-indexes make bench-indexes
step 21-indexes-writes make bench-indexes ARGS="--read-share 0 --blocks 6"
step 22-improvements make bench-improvements
step 23-improvements-writes make bench-improvements ARGS="--read-share 0 --blocks 6"
step 24-verify make verify

# What Docker's network costs: the same runs on the bridge and on the host's network, twice; 1 client shows
# the cost per request (each round trip counts), 8 clients whether it matters once the CPUs are full
step 30-bridge-a bridge_network
step 31-host-a host_network
step 32-host-b host_network
step 33-bridge-b bridge_network

final_design_on_cores

log "finished"
