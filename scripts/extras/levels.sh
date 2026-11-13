# shellcheck shell=bash
# Levels 3 to 5, beyond the assignment, for the Linux machine. Sourced by run.sh, not run.

source scripts/extras/lib/linux.sh

WRITES="--clients 1 8 --read-share 0 --duration 30 --blocks 4"

level_3() {
  docker_check
  step 00-build make build

  step 10-rebuild-baseline make rebuild
  step 11-preflight make preflight
  step 12-storage-baseline make storage ARGS="--label baseline"
  step 13-plans-baseline make plans ARGS="--label baseline"
  step 14-settle-baseline make settle
  step 15-answers-baseline make answers ARGS="--out $RESULTS-answers.md"
  step 16-time-baseline make time ARGS="--detailed $LONG_RUNS"
  step 17-concurrency-baseline make bench-concurrency
  step 18-lost-update make lost-update
  step 16-time-baseline-again make time ARGS="--detailed $LONG_RUNS"
  step 19-verify make verify

  step 20-indexes make bench-indexes
  step 21-indexes-writes make bench-indexes ARGS="--read-share 0 --blocks 6"
  step 22-improvements make bench-improvements
  step 23-improvements-writes make bench-improvements ARGS="--read-share 0 --blocks 6"
  step 24-verify make verify

  step 40-rebuild-optimized make rebuild-optimized
  step 41-preflight make preflight ARGS="--optimized"
  step 42-storage-optimized make storage ARGS="--label optimized"
  step 43-plans-optimized make plans ARGS="--label optimized --optimized"
  step 44-settle-optimized make settle ARGS="--optimized"
  step 45-answers-optimized make answers ARGS="--optimized --out $RESULTS-answers-optimized.md"
  step 46-time-optimized make time ARGS="--optimized --detailed $LONG_RUNS"
  step 47-concurrency-2-cores on_cores 2 make bench-concurrency ARGS="--optimized --blocks 4"
  step 46-time-optimized-again make time ARGS="--optimized --detailed $LONG_RUNS"
  step 49-verify make verify
}

level_4() {
  docker_check
  step 00-build make build
  step 10-rebuild make rebuild
  step 11-preflight make preflight
  step 12-batch-sizes make bench-batches
  step 13-ingestion make bench-ingest
  step 19-verify make verify
}

level_5() {
  docker_check
  step 00-build make build

  local other_seed=(env RELDOC_SAMPLE_SEED=7)
  step 10-seed-rebuild "${other_seed[@]}" make rebuild-optimized
  step 11-seed-settle "${other_seed[@]}" make settle ARGS="--optimized"
  step 12-seed-time "${other_seed[@]}" make time ARGS="--optimized --detailed $LONG_RUNS"
  step 13-seed-concurrency on_cores 2 "${other_seed[@]}" make bench-concurrency ARGS="--optimized --blocks 4"
  step 12-seed-time-again "${other_seed[@]}" make time ARGS="--optimized --detailed $LONG_RUNS"

  step 40-durability-rebuild make rebuild
  step 41-durability-settle make settle
  step 42-durability-full make bench-concurrency ARGS="$WRITES"
  step 43-durability-no-binlog env MYSQL_BINLOG=--disable-log-bin make bench-concurrency ARGS="$WRITES"
  step 44-durability-relaxed env MYSQL_BINLOG=--disable-log-bin MYSQL_FLUSH_AT_COMMIT=2 \
    MONGO_DURABLE_WRITES=false make bench-concurrency ARGS="$WRITES"
  step 45-durability-back-to-full docker compose up --detach --wait mysql mongo

  step 69-verify make verify
}
