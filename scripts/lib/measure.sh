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
  show_step "$name"
  "$@" >"$SESSION/$name.log" 2>&1
  touch "$SESSION/$name.done"
  log "done   $name"
}

# With monitoring on, Grafana shows the step a level is on: the Pushgateway keeps only the latest.
show_step() {
  [[ "${RELDOC_MONITORING:-}" == true ]] || return 0
  printf '# TYPE reldoc_level_step gauge\nreldoc_level_step{session="%s",step="%s"} %s\n' \
    "$SESSION_NAME" "$1" "$(date +%s)" |
    curl --silent --max-time 2 --data-binary @- \
      "http://localhost:${PUSHGATEWAY_HOST_PORT:-9091}/metrics/job/reldoc_level" >/dev/null || true
}
