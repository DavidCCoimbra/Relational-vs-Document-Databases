# Shared by the measurement scripts: a session folder per code version, resumable steps, and the
# checks on cores and Docker. Sourced, not run.

SESSION_PREFIX="${SESSION_PREFIX:-final}"
# The code that produced the session's results, kept next to them (ADR 0032).
VERSION="$(scripts/code_version.sh --archive data/code)"
# A sample seed other than the default gets its own sessions (ADR 0030).
if [[ -n "${BDA_SAMPLE_SEED:-}" && "${BDA_SAMPLE_SEED}" != 42 ]]; then
  SESSION_PREFIX="$SESSION_PREFIX-s$BDA_SAMPLE_SEED"
fi
SESSION="data/manifests/$SESSION_PREFIX-$VERSION"
mkdir -p "$SESSION"

log() { printf '%s  %s\n' "$(date -u +%H:%M:%S)" "$*" | tee -a "$SESSION/progress.log"; }

# Runs a step once. Run the script again and it continues from the first unfinished step.
step() {
  local name="$1"
  shift
  if [[ -e "$SESSION/$name.done" ]]; then
    log "skip   $name"
    return
  fi
  log "start  $name"
  "$@" >"$SESSION/$name.log" 2>&1
  touch "$SESSION/$name.done"
  log "done   $name"
}

# The batch sizes a level's sweep chose, for every command after it (ADR 0029). Run on every
# pass, including a resumed one, so the steps after the sweep always see them.
use_thresholds() { # use_thresholds LEVEL
  eval "$(python3 -I scripts/thresholds_env.py --level "$1")"
}

cores() { # how many, in the order they are used: cores 0 to 3, with SMT off (4, 5 and 7 are the client's)
  local all=(0 2 4 6)
  local IFS=,
  echo "${all[*]:0:$1}"
}

# Every command that starts the client must see the same limits: `docker compose run` recreates
# the databases when they differ from what it reads, so they go in the environment of the run too.
on_cores() { # on_cores COUNT COMMAND...: runs a command with the databases on that many cores
  local count="$1"
  shift
  DB_CPUS="$count" DB_CPUSET="$(cores "$count")" "$@"
  check_cores "$count"
}

check_cores() { # the cores the databases really ran on, from Docker, after the command
  local expected actual
  expected="$(cores "$1")"
  for service in mysql mongo; do
    actual="$(docker inspect "bda-movies-$service-1" --format '{{.HostConfig.CpusetCpus}}')"
    echo "$service on CPUs $actual"
    [[ "$actual" == "$expected" ]] || { echo "$service is on $actual, not $expected"; exit 1; }
  done
}

docker_check() {
  [[ "$(docker context show)" == "default" ]] || { echo "Docker is not on the native engine"; exit 1; }
  ! systemctl --user is-active --quiet docker-desktop || { echo "Close Docker Desktop"; exit 1; }
}
