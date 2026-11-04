# shellcheck shell=bash
# The Linux machine of the official runs: the native Docker engine, the databases pinned to
# chosen cores, and the batch sizes a sweep chose. Sourced by the levels 3 to 6, not run.

docker_check() {
  [[ "${RUN_DRY:-0}" == 1 ]] && return
  [[ "$(docker context show)" == "default" ]] || { echo "Docker is not on the native engine"; exit 1; }
  ! systemctl --user is-active --quiet docker-desktop || { echo "Close Docker Desktop"; exit 1; }
}

cores() { # how many, in the order they are used: cores 0 to 3, with SMT off (4, 5 and 7 are the client's)
  local all=(0 2 4 6)
  local IFS=,
  echo "${all[*]:0:$1}"
}

# Every command that starts the client must see the same limits: `docker compose run` recreates
# the databases when they differ from what it reads, so they go in the environment of the run too.
on_cores() { # on_cores COUNT COMMAND...: runs a command with the databases on that many cores
  local count="$1" core
  shift
  for core in ${BENCH_CPUSET//,/ }; do
    [[ ",$(cores "$count")," != *",$core,"* ]] || { echo "core $core is the client's and the databases'"; exit 1; }
  done
  DB_CPUS="$count" DB_CPUSET="$(cores "$count")" "$@"
  check_cores "$count"
}

check_cores() { # the cores the databases really ran on, from Docker, after the command
  local expected actual
  expected="$(cores "$1")"
  for service in mysql mongo; do
    actual="$(docker inspect "reldoc-movies-$service-1" --format '{{.HostConfig.CpusetCpus}}')"
    echo "$service on CPUs $actual"
    [[ "$actual" == "$expected" ]] || { echo "$service is on $actual, not $expected"; exit 1; }
  done
}

# The batch sizes the last sweep of a data level chose (level 4), for every command after it.
# Without a sweep the defaults stay, and the log says so.
use_thresholds() { # use_thresholds DATA_LEVEL
  [[ "${RUN_DRY:-0}" == 1 ]] && return
  unset RELDOC_MYSQL_BATCH_SIZE RELDOC_MONGO_BATCH_SIZE # never the sizes of an earlier data level
  if exports="$(python3 -I scripts/extras/thresholds_env.py --level "$1" 2>/dev/null)"; then
    eval "$exports"
  else
    log "no batch-size sweep for $1: the default batch sizes are used"
  fi
}
