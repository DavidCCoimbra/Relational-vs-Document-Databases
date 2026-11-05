# shellcheck shell=bash
# The Linux machine of the official runs: the native Docker engine, the databases pinned to
# chosen cores, and the batch sizes a sweep chose. Sourced by the levels 3 to 6, not run.

docker_check() {
  [[ "${RUN_DRY:-0}" == 1 ]] && return
  [[ "$(docker context show)" == "default" ]] || { echo "Docker is not on the native engine"; exit 1; }
  ! systemctl --user is-active --quiet docker-desktop || { echo "Close Docker Desktop"; exit 1; }
}

# Where each part runs, on the machine of the official runs (Intel i9-14900KF, SMT off):
# - the databases on P-cores 0, 2, 4, 6 (physical cores 0 to 3, 5.7 GHz), in this order;
# - the measuring client on P-cores 8 and 10 (physical cores 4 and 5, 5.7 GHz);
# - monitoring, Jaeger and the results app on the E-cores, 16 to 31, away from both;
# - P-cores 12 to 15 unused: they boost to 6.0 GHz, and one side on them would be unfair.
# Another machine sets its own in .env (DB_CORES as a list, BENCH_CPUSET and AUX_CPUSET as Docker
# cpusets); `lscpu -e` shows which CPUs are which.
env_value() { # env_value NAME: its value in .env, or nothing; the shell's own value wins
  grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '"'
}
DB_CORES="${DB_CORES:-$(env_value DB_CORES)}"
BENCH_CPUSET="${BENCH_CPUSET:-$(env_value BENCH_CPUSET)}"
AUX_CPUSET="${AUX_CPUSET:-$(env_value AUX_CPUSET)}"
DB_CORES="${DB_CORES:-0 2 4 6}"
BENCH_CPUSET="${BENCH_CPUSET:-8,10}"
AUX_CPUSET="${AUX_CPUSET:-16-31}"
export BENCH_CPUSET AUX_CPUSET

cores() { # cores COUNT: the first COUNT database cores, as a Docker cpuset
  local -a all
  read -r -a all <<<"$DB_CORES"
  ((${1} <= ${#all[@]})) || { echo "only ${#all[@]} database cores in DB_CORES, $1 asked" >&2; exit 1; }
  local IFS=,
  echo "${all[*]:0:$1}"
}

# Every step of a Linux level runs with the databases on their two default cores, not only those
# under on_cores: otherwise they float over every CPU, and preflight rightly refuses the run.
DB_CPUS="${DB_CPUS:-2}"
DB_CPUSET="${DB_CPUSET:-$(cores "$DB_CPUS")}"
export DB_CPUS DB_CPUSET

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
