# shellcheck shell=bash
# The levels beyond the assignment (3 to 6), for the Linux machine of the official runs. Sourced
# by scripts/run.sh, not run. Each level is a list of resumable steps.

source scripts/extras/lib/linux.sh

CELL="--clients 8 --duration 30 --blocks 2"
WRITES="--clients 1 8 --read-share 0 --duration 30 --blocks 4"

# Level 2's measurements with method: a quiet machine checked first, every load settled before it
# is measured, more blocks for the writes, the database's CPU with each call, the final design on
# pinned cores. Also the body of level 6, once per data level (PREFIX keeps their steps apart).
fair_method() { # fair_method [PREFIX] [TIME_RUNS]: each time measured twice, apart
  local p="${1:-}" runs="${2-$LONG_RUNS}"
  use_thresholds "${RELDOC_LEVEL:-100k}"

  step "${p}10-rebuild-baseline" make rebuild
  step "${p}11-preflight" make preflight
  step "${p}12-storage-baseline" make storage ARGS="--label baseline"
  step "${p}13-plans-baseline" make plans ARGS="--label baseline"
  step "${p}14-settle-baseline" make settle
  step "${p}15-answers-baseline" make answers ARGS="--out $RESULTS-${p}answers.md"
  step "${p}16-time-baseline" make time ARGS="--detailed $runs"
  step "${p}17-concurrency-baseline" make bench-concurrency
  step "${p}18-lost-update" make lost-update
  step "${p}16-time-baseline-again" make time ARGS="--detailed $runs"
  step "${p}19-verify" make verify

  step "${p}20-indexes" make bench-indexes
  step "${p}21-indexes-writes" make bench-indexes ARGS="--read-share 0 --blocks 6"
  step "${p}22-improvements" make bench-improvements
  step "${p}23-improvements-writes" make bench-improvements ARGS="--read-share 0 --blocks 6"
  step "${p}24-verify" make verify

  step "${p}40-rebuild-optimized" make rebuild-optimized
  step "${p}41-preflight" make preflight ARGS="--optimized"
  step "${p}42-storage-optimized" make storage ARGS="--label optimized"
  step "${p}43-plans-optimized" make plans ARGS="--label optimized --optimized"
  step "${p}44-settle-optimized" make settle ARGS="--optimized"
  step "${p}45-answers-optimized" make answers ARGS="--optimized --out $RESULTS-${p}answers-optimized.md"
  step "${p}46-time-optimized" make time ARGS="--optimized --detailed $runs"
  step "${p}47-concurrency-2-cores" on_cores 2 make bench-concurrency ARGS="--optimized --blocks 4"
  step "${p}46-time-optimized-again" make time ARGS="--optimized --detailed $runs"
  step "${p}49-verify" make verify
}

level_3() {
  docker_check
  step 00-build make build
  fair_method
}

# What each engine needs to be at its best, so the comparison is between their best: the batch
# sizes each loads fastest with, how parallel loads and the usual bulk-load tricks change the
# load, and what each index group costs to build.
level_4() {
  docker_check
  step 00-build make build
  step 01-rebuild-for-thresholds make rebuild
  step 02-preflight make preflight
  step 03-thresholds make bench-thresholds ARGS="--skip-parse"
  use_thresholds "${RELDOC_LEVEL:-100k}"

  step 10-rebuild make rebuild
  step 11-preflight make preflight
  step 12-ingestion make bench-ingest
  step 13-bulk-load make bench-ingest ARGS="--mysql-bulk --blocks 6"
  step 14-rebuild make rebuild
  step 15-index-builds make bench-index-builds
  step 19-verify make verify
}

restart_databases() { # keeps the data, empties the caches
  docker compose restart mysql mongo
  docker compose up --detach --wait mysql mongo
}

host_network() {
  local compose=(docker compose -f compose.yaml -f docker/extras/compose.host-network.yaml)
  "${compose[@]}" up --detach --wait mysql mongo
  "${compose[@]}" run --rm bench reldoc bench-concurrency --clients 1 8 --duration 30 --blocks 2
  docker compose up --detach --wait mysql mongo
}

bridge_network() {
  make bench-concurrency ARGS="--clients 1 8 --duration 30 --blocks 2"
}

# Whether the conclusions survive other conditions: another sample of the same size, the time a
# fresh load takes to settle and a cold cache, each layer of durability, the number of cores, and
# Docker's network.
level_5() {
  docker_check
  step 00-build make build
  use_thresholds "${RELDOC_LEVEL:-100k}"

  local seed=(env RELDOC_SAMPLE_SEED=7)
  step 10-seed-rebuild "${seed[@]}" make rebuild-optimized
  step 11-seed-settle "${seed[@]}" make settle ARGS="--optimized"
  step 12-seed-time "${seed[@]}" make time ARGS="--optimized --detailed $LONG_RUNS"
  step 13-seed-concurrency on_cores 2 "${seed[@]}" make bench-concurrency ARGS="--optimized --blocks 4"
  step 12-seed-time-again "${seed[@]}" make time ARGS="--optimized --detailed $LONG_RUNS"

  step 20-drift-rebuild make rebuild
  step 21-drift-preflight make preflight
  for sample in 1 2 3 4 5 6 7 8; do
    step "2${sample}-drift-after-load-${sample}" make bench-concurrency ARGS="$CELL"
  done
  step 30-drift-restart restart_databases
  for sample in 1 2 3; do
    step "3${sample}-drift-after-restart-${sample}" make bench-concurrency ARGS="$CELL"
  done

  step 40-durability-rebuild make rebuild
  step 41-durability-settle make settle
  step 42-durability-full make bench-concurrency ARGS="$WRITES"
  step 43-durability-no-binlog env MYSQL_BINLOG=--disable-log-bin make bench-concurrency ARGS="$WRITES"
  step 44-durability-relaxed env MYSQL_BINLOG=--disable-log-bin MYSQL_FLUSH_AT_COMMIT=2 \
    MONGO_DURABLE_WRITES=false make bench-concurrency ARGS="$WRITES"
  step 45-durability-back-to-full docker compose up --detach --wait mysql mongo

  step 50-cores-rebuild-optimized make rebuild-optimized
  step 51-cores-settle make settle ARGS="--optimized"
  for count in 2 1 4; do
    step "5$((count + 1))-cores-${count}" on_cores "$count" make bench-concurrency ARGS="--optimized --blocks 4"
  done
  step 56-cores-back-to-2 on_cores 2 docker compose up --detach --wait mysql mongo

  step 60-network-bridge-a bridge_network
  step 61-network-host-a host_network
  step 62-network-host-b host_network
  step 63-network-bridge-b bridge_network
  step 69-verify make verify
}

# The fair method again as the data grows, each data level with its own batch-size sweep, and the
# four-core point at the two largest.
level_6() {
  docker_check
  step 00-build make build
  local data
  for data in 1m 10m full; do
    export RELDOC_LEVEL="$data"
    step "${data}-01-rebuild-for-thresholds" make rebuild
    step "${data}-02-thresholds" make bench-thresholds ARGS="--skip-parse"
    # 100 runs of the baseline R10 at 10M or full rows would take hours; the default 30 there,
    # unless RUNS asks for a number.
    if [[ "$data" == 1m || -n "${RUNS:-}" ]]; then
      fair_method "${data}-"
    else
      fair_method "${data}-" ""
    fi
    if [[ "$data" != 1m ]]; then
      step "${data}-50-concurrency-4-cores" on_cores 4 make bench-concurrency ARGS="--optimized --blocks 4"
      step "${data}-51-back-to-2-cores" on_cores 2 docker compose up --detach --wait mysql mongo
    fi
  done
  unset RELDOC_LEVEL
}
