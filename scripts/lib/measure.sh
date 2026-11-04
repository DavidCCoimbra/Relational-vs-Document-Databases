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
SESSION="data/manifests/$SESSION_PREFIX-$VERSION"
[[ "${RUN_DRY:-0}" == 1 ]] || mkdir -p "$SESSION"

log() { printf '%s  %s\n' "$(date -u +%H:%M:%S)" "$*" | tee -a "$SESSION/progress.log"; }

# Runs a step once. Run the level again and it continues from the first unfinished step.
# With RUN_DRY=1 it only prints what it would run.
step() {
  local name="$1"
  shift
  if [[ "${RUN_DRY:-0}" == 1 ]]; then
    printf '%-34s %s\n' "$name" "$*"
    return
  fi
  if [[ -e "$SESSION/$name.done" ]]; then
    log "skip   $name"
    return
  fi
  log "start  $name"
  "$@" >"$SESSION/$name.log" 2>&1
  touch "$SESSION/$name.done"
  log "done   $name"
}
