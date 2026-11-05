# shellcheck shell=bash
# Shared by the levels: a session folder per level and code version, and resumable steps.
# Sourced, not run.

SESSION_PREFIX="${SESSION_PREFIX:-session}"
# The code that produced the session's results, kept next to them (not on a dry run).
if [[ "${RUN_DRY:-0}" == 1 ]]; then
  VERSION="$(scripts/code_version.sh)"
else
  VERSION="$(scripts/code_version.sh --archive data/code)"
fi
# A sample seed other than the default gets its own sessions.
if [[ -n "${RELDOC_SAMPLE_SEED:-}" && "${RELDOC_SAMPLE_SEED}" != 42 ]]; then
  SESSION_PREFIX="$SESSION_PREFIX-s$RELDOC_SAMPLE_SEED"
fi
# Named with the time first, like the reports, so a listing reads in order. Every run is a new
# session, kept as history, except one that stopped halfway: the latest session of the same level
# and code version without a `finished` mark is resumed, unless FRESH=1 asks for a new one.
SESSION_NAME=""
# A fresh clone has no data/manifests yet (it is ignored by git): without it, the search below
# fails and, with `set -e`, ends the run before its first step.
mkdir -p data/manifests
if [[ "${FRESH:-0}" != 1 ]]; then
  latest="$(find data/manifests -maxdepth 1 -type d -name "*_${SESSION_PREFIX}_${VERSION}" 2>/dev/null | sort | tail -1)"
  if [[ -n "$latest" && ! -e "$latest/finished" ]]; then
    SESSION_NAME="$(basename "$latest")"
  fi
fi
if [[ -z "$SESSION_NAME" ]]; then
  SESSION_NAME="$(date -u +%Y_%m_%d_%H%M%S)_${SESSION_PREFIX}_${VERSION}"
fi
SESSION="data/manifests/$SESSION_NAME"
[[ "${RUN_DRY:-0}" == 1 ]] || mkdir -p "$SESSION"

log() { printf '%s  %s\n' "$(date -u +%H:%M:%S)" "$*" | tee -a "$SESSION/progress.log"; }

source scripts/lib/live.sh

# Runs a step once. Run the level again and it continues from the first unfinished step.
# With RUN_DRY=1 it only prints what it would run; with STEP_COUNTING=1 it only lists it.
step() {
  local name="$1" began
  shift
  if [[ "${STEP_COUNTING:-0}" == 1 ]]; then
    LIVE_ORDER+=("$name")
    return
  fi
  if [[ "${RUN_DRY:-0}" == 1 ]]; then
    printf '%-34s %s\n' "$name" "$*"
    return
  fi
  if [[ -e "$SESSION/$name.done" ]]; then
    log "skip   $name"
    live_skipped "$name"
    return
  fi
  log "start  $name"
  live_started "$name"
  began="$(date +%s)"
  if ! "$@" >"$SESSION/$name.log" 2>&1; then
    log "failed $name: see $SESSION/$name.log"
    live_failed "$name"
    exit 1
  fi
  touch "$SESSION/$name.done"
  log "done   $name"
  live_done "$name" "$(($(date +%s) - began))"
}
