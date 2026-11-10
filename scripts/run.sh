#!/usr/bin/env bash
# One level of the measurements, from the class demo (1) to the research campaign (5). Each level
# answers its own question and runs on its own. Every run is a new session, kept as history; a
# run that stopped halfway is continued by the next one, from the step where it stopped.
#
#   scripts/run.sh 1             # or: make level-1
#   FRESH=1 scripts/run.sh 1     # or: make level-1 FRESH=1, a new session even after a stop
#   RUN_DRY=1 scripts/run.sh 3   # only prints the steps
#
#   0  The assignment, fastest: build, verify, time every query and write, optimize, time again,
#      with 30 runs each and no answers check
#   1  Class, minutes: build, verify, time every query and write, optimize, time again
#   2  Assignment, about an hour: plans, storage, concurrency and the cost on writes, before
#      and after
#   3  Fair method, Linux: the same with a quiet machine, settling, more blocks, the database's
#      CPU and the lost update
#   4  Loading, Linux: sequential against parallel loads, interleaved
#   5  Robustness, Linux: another sample seed, and each layer of durability
set -euo pipefail
cd "$(dirname "$0")/.."

LEVEL_NUMBER="${1:?usage: scripts/run.sh 0|1|2|3|4|5}"
SESSION_PREFIX="level-$LEVEL_NUMBER"
source scripts/lib/measure.sh
# On Linux every level pins the databases and the client to their own cores, the
# class levels included: unpinned, the databases can land on slower cores (E-cores on a hybrid
# CPU) and the numbers change from run to run. Not on Linux, nothing is pinned.
if [[ "$(uname -s)" == Linux ]]; then
  source scripts/extras/lib/linux.sh
fi
# Every report a step writes says which session it belongs to, so the summary never mixes runs.
export RELDOC_SESSION="$SESSION_NAME"

# Few client counts and short runs: enough for the before and after, in about an hour.
ASSIGNMENT_CONCURRENCY="--clients 1 4 16 --duration 20"

# The results carry the session's name: the same time and code version as its reports.
RESULTS="data/results/$SESSION_NAME"

# Just what the assignment asks: the ETL working on 100k (with verify), and the time of each read
# and write before and after the indexes. Ten measured runs instead of 30 (the baseline R10 in
# MySQL takes seconds a call), and no answers check: about half of level 1.
QUICK_RUNS="--runs 30 --warmup 1"
# From level 2 up, the time of each query is measured over more runs, and every level that times
# the queries times them again later in the same session: the summary compares the two medians
# and marks any that moved more than 10%, so a number is only trusted once it repeats.
LONG_RUNS="--runs 100 --warmup 5"
# RUNS=N (make level-N RUNS=N, make level-full RUNS=N) sets the measured runs of every timing in
# the level instead; balanced alternation needs an even number.
LEVEL1_RUNS=""
if [[ -n "${RUNS:-}" ]]; then
  [[ "$RUNS" =~ ^[0-9]+$ ]] && ((RUNS > 0 && RUNS % 2 == 0)) || {
    echo "RUNS must be an even number above 0, got '$RUNS'"
    exit 1
  }
  QUICK_RUNS="--runs $RUNS --warmup 1"
  LONG_RUNS="--runs $RUNS --warmup 5"
  LEVEL1_RUNS="--runs $RUNS"
fi
export RUNS

level_0() {
  step 01-rebuild make rebuild
  step 02-time make time ARGS="$QUICK_RUNS"
  step 03-optimize make optimize
  step 04-time-optimized make time ARGS="--optimized $QUICK_RUNS"
}

level_1() {
  step 01-rebuild make rebuild
  step 02-answers make answers ARGS="--out $RESULTS-answers.md"
  step 03-time make time ARGS="$LEVEL1_RUNS"
  step 03-time-again make time ARGS="$LEVEL1_RUNS"
  step 04-optimize make optimize
  step 05-answers-optimized make answers ARGS="--optimized --out $RESULTS-answers-optimized.md"
  step 06-time-optimized make time ARGS="--optimized $LEVEL1_RUNS"
  step 06-time-optimized-again make time ARGS="--optimized $LEVEL1_RUNS"
}

level_2() {
  step 01-rebuild make rebuild
  step 02-load-30-times make load ROUNDS=30
  step 03-verify make verify

  step 10-storage-baseline make storage ARGS="--label baseline"
  step 11-plans-baseline make plans ARGS="--label baseline"
  step 12-answers-baseline make answers ARGS="--out $RESULTS-answers.md"
  step 13-time-baseline make time ARGS="$LONG_RUNS"
  step 14-concurrency-baseline make bench-concurrency ARGS="$ASSIGNMENT_CONCURRENCY"
  step 13-time-baseline-again make time ARGS="$LONG_RUNS"

  step 20-indexes make bench-indexes
  step 21-indexes-writes make bench-indexes ARGS="--read-share 0"
  step 22-improvements make bench-improvements
  step 23-improvements-writes make bench-improvements ARGS="--read-share 0"

  step 30-optimize make optimize
  step 31-storage-optimized make storage ARGS="--label optimized"
  step 32-plans-optimized make plans ARGS="--label optimized --optimized"
  step 33-answers-optimized make answers ARGS="--optimized --out $RESULTS-answers-optimized.md"
  step 34-time-optimized make time ARGS="--optimized $LONG_RUNS"
  step 35-concurrency-optimized make bench-concurrency ARGS="$ASSIGNMENT_CONCURRENCY --optimized"
  step 34-time-optimized-again make time ARGS="--optimized $LONG_RUNS"
  step 36-optimize-every-group make optimize ARGS="--groups 1 2 3 4 5 6"
  step 37-time-every-group make time ARGS="--optimized --label every-group $LONG_RUNS"
  step 38-optimize-kept make optimize
  step 40-verify make verify
}

run_level() {
  case "$LEVEL_NUMBER" in
    0) level_0 ;;
    1) level_1 ;;
    2) level_2 ;;
    3 | 4 | 5)
      source scripts/extras/levels.sh
      "level_$LEVEL_NUMBER"
      ;;
    *)
      echo "no level $LEVEL_NUMBER: choose 0 to 5"
      exit 1
      ;;
  esac
}

whole_level() {
  run_level
  step 98-summary make summary ARGS="--out $RESULTS.md"
}

plan_steps whole_level
whole_level
if ! is_dry_run; then
  cat "$RESULTS.md"
  touch "$SESSION/finished"
  log "finished: the results are in $RESULTS.md"
fi
