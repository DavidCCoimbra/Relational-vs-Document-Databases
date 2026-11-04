# shellcheck shell=bash
# With MONITORING=1, what the "Benchmark live" dashboard shows about the level itself: the step
# it is on, how many are done, how long each took, and how long the last finished run of the
# same level took for it. Each push replaces the previous one in the Pushgateway. Without
# monitoring every function here does nothing. Sourced by measure.sh, not run.

LIVE_GATEWAY="http://localhost:${PUSHGATEWAY_HOST_PORT:-9091}"
LIVE_STARTED="$(date +%s)"
LIVE_ORDER=()
LIVE_DONE=()
LIVE_EXPECTED="$SESSION/expected-seconds" # "step seconds" per line, from the last finished run

live_on() { [[ "${RELDOC_MONITORING:-}" == true && "${RUN_DRY:-0}" != 1 ]]; }

live_push() { # live_push GROUP: the metrics read from stdin replace that group
  curl --silent --max-time 2 -X PUT --data-binary @- "$LIVE_GATEWAY/metrics/job/$1" >/dev/null || true
}

live_wipe() { # every run starts clean
  live_on || return 0
  curl --silent --max-time 2 -X PUT "$LIVE_GATEWAY/api/v1/admin/wipe" >/dev/null || true
}

# How long each step took the last time this level finished, read from its progress.log.
live_expect() {
  live_on || return 0
  local previous
  previous="$(find data/manifests -maxdepth 2 -name finished \
    \( -path "*_level-${LEVEL_NUMBER}_*" -o -path "*_level-${LEVEL_NUMBER}-monitoring_*" \) |
    sort | tail -1)"
  [[ -n "$previous" ]] || return 0
  awk '{ split($1, t, ":"); s = t[1] * 3600 + t[2] * 60 + t[3] }
    $2 == "start" { began[$3] = s }
    $2 == "done" && ($3 in began) { d = s - began[$3]; if (d < 0) d += 86400; print $3, d }' \
    "$(dirname "$previous")/progress.log" >"$LIVE_EXPECTED"
  awk 'BEGIN { print "# TYPE reldoc_level_step_expected_seconds gauge" }
    { printf "reldoc_level_step_expected_seconds{step=\"%s\"} %s\n", $1, $2 }' "$LIVE_EXPECTED" |
    live_push reldoc_level_expected
}

live_status() { # live_status STEP: the step now, the count, and the time the rest should take
  live_on || return 0
  local left
  left="$([[ -s "$LIVE_EXPECTED" ]] && printf '%s\n' "${LIVE_ORDER[@]}" |
    awk -v done="${LIVE_DONE[*]:-}" 'NR == FNR { expected[$1] = $2; next }
      BEGIN { split(done, list, " "); for (i in list) finished[list[i]] = 1 }
      !($1 in finished) && ($1 in expected) { sum += expected[$1] } END { print sum + 0 }' \
      "$LIVE_EXPECTED" - || true)"
  {
    echo "# TYPE reldoc_level_step gauge"
    echo "reldoc_level_step{session=\"$SESSION_NAME\",step=\"$1\"} $(date +%s)"
    echo "reldoc_level_steps_total ${#LIVE_ORDER[@]}"
    echo "reldoc_level_steps_done ${#LIVE_DONE[@]}"
    echo "reldoc_level_started_seconds $LIVE_STARTED"
    if [[ -n "$left" ]]; then echo "reldoc_level_left_seconds $left"; fi
  } | live_push reldoc_level
}

live_started() { live_status "$1"; }

live_done() { # live_done STEP SECONDS
  live_on || return 0
  LIVE_DONE+=("$1")
  printf '# TYPE reldoc_level_step_seconds gauge\nreldoc_level_step_seconds %s\n' "$2" |
    live_push "reldoc_level_durations/step/$1"
  live_status "$1"
}

live_skipped() { if live_on; then LIVE_DONE+=("$1"); fi; }

live_failed() { live_status "FAILED $1"; }

live_finished() { live_status finished; }
