#!/usr/bin/env bash
# One level of the measurements, from the class demo (1) to the research campaign (6). Each level
# answers its own question and runs on its own. Every run is a new session, kept as history; a
# run that stopped halfway is continued by the next one, from the step where it stopped.
#
#   scripts/run.sh 1             # or: make level-1
#   FRESH=1 scripts/run.sh 1     # or: make level-1 FRESH=1, a new session even after a stop
#   RUN_DRY=1 scripts/run.sh 3   # only prints the steps
#
#   0  The assignment, fastest: build, verify, time every query and write, optimize, time again,
#      with 10 runs each and no answers or figures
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

LEVEL_NUMBER="${1:?usage: scripts/run.sh 0|1|2|3|4|5|6}"
SESSION_PREFIX="level-$LEVEL_NUMBER"
source scripts/lib/measure.sh
# On Linux every level pins the databases and the client to their own cores, the
# class levels included: unpinned, the databases can land on slower cores (E-cores on a hybrid
# CPU) and the numbers change from run to run. A Mac's Docker runs in a VM; nothing to pin there.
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
# MySQL takes seconds a call), no answers check and no figures: about half of level 1.
QUICK_RUNS="--runs 10 --warmup 1"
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
  LEVEL1_RUNS=" --runs $RUNS"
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
  step 06-time-optimized make time ARGS="--optimized$LEVEL1_RUNS"
  step 06-time-optimized-again make time ARGS="--optimized$LEVEL1_RUNS"
}

level_2() {
  step 01-rebuild make rebuild
  step 02-load-five-times make load ROUNDS=5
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
  step 40-verify make verify
}

run_level() {
  case "$LEVEL_NUMBER" in
    0) level_0 ;;
    1) level_1 ;;
    2) level_2 ;;
    3 | 4 | 5 | 6)
      source scripts/extras/levels.sh
      "level_$LEVEL_NUMBER"
      ;;
    *)
      echo "no level $LEVEL_NUMBER: choose 0 to 6"
      exit 1
      ;;
  esac
}

run_level
step 98-summary make summary ARGS="--out $RESULTS.md"
((LEVEL_NUMBER == 0)) || step 99-figures make figures ARGS="--out $RESULTS-figures"
if [[ "${RUN_DRY:-0}" != 1 ]]; then
  cat "$RESULTS.md"
  touch "$SESSION/finished"
  log "finished: the results are in $RESULTS.md and $RESULTS-figures/"
fi
