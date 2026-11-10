# shellcheck shell=bash
# Shared by the levels: a session folder per level and code version, and resumable steps.
# Sourced, not run.

# True on a dry run (RUN_DRY=1): the steps are only printed, nothing is run or written.
is_dry_run() { [[ "${RUN_DRY:-0}" == 1 ]]; }

readonly DEFAULT_SAMPLE_SEED=42
SESSION_PREFIX="${SESSION_PREFIX:-session}"
# The code that produced the session's results, kept next to them (not on a dry run).
if is_dry_run; then
  VERSION="$(scripts/code_version.sh)"
else
  VERSION="$(scripts/code_version.sh --archive data/code)"
fi
# A sample seed other than the default gets its own sessions.
if [[ -n "${RELDOC_SAMPLE_SEED:-}" && "${RELDOC_SAMPLE_SEED}" != "$DEFAULT_SAMPLE_SEED" ]]; then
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
is_dry_run || mkdir -p "$SESSION"

# Writes the session's plan.txt: the name of every step the given command would run, in order.
plan_steps() { # plan_steps COMMAND...
  is_dry_run && return
  : >"$SESSION/plan.txt"
  STEP_PLANNING=1 "$@"
}

log() { printf '%s  %s\n' "$(date -u '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$SESSION/progress.log"; }

# Runs a step once. Run the level again and it continues from the first unfinished step.
# With RUN_DRY=1 it only prints what it would run; with STEP_PLANNING=1 it only adds its name to
# the session's plan.txt, which `make status` reads to know how many steps there are.
step() {
  local name="$1" where
  shift
  if [[ "${STEP_PLANNING:-0}" == 1 ]]; then
    echo "$name" >>"$SESSION/plan.txt"
    return
  fi
  if is_dry_run; then
    printf '%-34s %s\n' "$name" "$*"
    return
  fi
  if [[ -e "$SESSION/$name.done" ]]; then
    log "skip   $name"
    return
  fi
  # Where the level is: [step/total], percent and time left (scripts/status.py); never fatal.
  where="$(python3 -I scripts/status.py --line --session "$SESSION_NAME" 2>/dev/null || true)"
  log "start  $name${where:+  $where}"
  if ! "$@" >"$SESSION/$name.log" 2>&1; then
    log "failed $name: see $SESSION/$name.log"
    exit 1
  fi
  touch "$SESSION/$name.done"
  log "done   $name"
}
