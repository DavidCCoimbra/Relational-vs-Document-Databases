# shellcheck shell=bash
# Sessions and resumable steps for the levels. Sourced by run.sh and run_full.sh, not run.

readonly DEFAULT_SAMPLE_SEED=42

is_dry_run() { [[ "${RUN_DRY:-0}" == 1 ]]; }

is_planning() { [[ "${STEP_PLANNING:-0}" == 1 ]]; }

code_version() {
  if is_dry_run; then
    scripts/code_version.sh
  else
    scripts/code_version.sh --archive data/code
  fi
}

session_prefix() {
  local prefix="${SESSION_PREFIX:-session}" seed="${RELDOC_SAMPLE_SEED:-$DEFAULT_SAMPLE_SEED}"
  if [[ "$seed" != "$DEFAULT_SAMPLE_SEED" ]]; then
    prefix="$prefix-s$seed"
  fi
  echo "$prefix"
}

unfinished_session() {
  local latest
  [[ "${FRESH:-0}" != 1 ]] || return 1
  latest="$(find data/manifests -maxdepth 1 -type d -name "*_${SESSION_PREFIX}_${VERSION}" | sort | tail -1)"
  [[ -n "$latest" && ! -e "$latest/finished" ]] || return 1
  basename "$latest"
}

new_session() {
  echo "$(date -u +%Y_%m_%d_%H%M%S)_${SESSION_PREFIX}_${VERSION}"
}

mkdir -p data/manifests
VERSION="$(code_version)"
SESSION_PREFIX="$(session_prefix)"
SESSION_NAME="$(unfinished_session || new_session)"
SESSION="data/manifests/$SESSION_NAME"
is_dry_run || mkdir -p "$SESSION"

plan_steps() {
  is_dry_run && return
  : >"$SESSION/plan.txt"
  STEP_PLANNING=1 "$@"
}

log() { printf '%s  %s\n' "$(date -u '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$SESSION/progress.log"; }

step() {
  local name="$1" where
  shift
  if is_planning; then
    echo "$name" >>"$SESSION/plan.txt"
  elif is_dry_run; then
    printf '%-34s %s\n' "$name" "$*"
  elif [[ -e "$SESSION/$name.done" ]]; then
    log "skip   $name"
  else
    where="$(python3 -I scripts/status.py --line --session "$SESSION_NAME" 2>/dev/null || true)"
    log "start  $name${where:+  $where}"
    "$@" >"$SESSION/$name.log" 2>&1 || {
      log "failed $name: see $SESSION/$name.log"
      exit 1
    }
    touch "$SESSION/$name.done"
    log "done   $name"
  fi
}
