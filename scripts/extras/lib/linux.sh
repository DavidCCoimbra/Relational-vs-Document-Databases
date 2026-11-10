# shellcheck shell=bash
# The Linux machine of the official runs: the native Docker engine and the databases pinned to
# chosen cores. Sourced by scripts/run.sh on Linux, for every level, not run.

docker_check() {
  is_dry_run && return
  [[ "$(docker context show)" == "default" ]] || { echo "Docker is not on the native engine"; exit 1; }
  ! systemctl --user is-active --quiet docker-desktop || { echo "Close Docker Desktop"; exit 1; }
}

# Where each part runs, on the machine of the official runs (Intel i9-14900KF, SMT off):
# - the databases on P-cores 0 and 2 (physical cores 0 and 1, 5.7 GHz), in this order;
# - P-cores 4 and 6 left free, between the databases and the client;
# - the measuring client on P-cores 8 and 10 (physical cores 4 and 5, 5.7 GHz);
# - P-cores 12 to 15 unused: they boost to 6.0 GHz, and one side on them would be unfair.
# Another machine sets its own in .env (DB_CORES as a list, BENCH_CPUSET as a Docker cpuset); `lscpu -e` shows which CPUs are which.
env_value() { # env_value NAME: its value in .env, or nothing; the shell's own value wins
  grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '"'
}
DB_CORES="${DB_CORES:-$(env_value DB_CORES)}"
BENCH_CPUSET="${BENCH_CPUSET:-$(env_value BENCH_CPUSET)}"
DB_CORES="${DB_CORES:-0 2}"
BENCH_CPUSET="${BENCH_CPUSET:-8,10}"
export BENCH_CPUSET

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
  local expected actual service
  expected="$(cores "$1")"
  for service in mysql mongo; do
    actual="$(docker inspect "reldoc-movies-$service-1" --format '{{.HostConfig.CpusetCpus}}')"
    echo "$service on CPUs $actual"
    [[ "$actual" == "$expected" ]] || { echo "$service is on $actual, not $expected"; exit 1; }
  done
}
