# shellcheck shell=bash
# Docker checks and database cores for the Linux machine. Sourced by run.sh on Linux, not run.

docker_check() {
  is_dry_run && return
  [[ "$(docker context show)" == "default" ]] || { echo "Docker is not on the native engine"; exit 1; }
  ! systemctl --user is-active --quiet docker-desktop || { echo "Close Docker Desktop"; exit 1; }
}

setting() {
  local value="${!1:-}"
  [[ -n "$value" ]] || value="$(grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '"' || true)"
  echo "${value:-$2}"
}

DB_CORES="$(setting DB_CORES "0 2")"
BENCH_CPUSET="$(setting BENCH_CPUSET "8,10")"
export BENCH_CPUSET

cores() {
  local -a all
  read -r -a all <<<"$DB_CORES"
  ((${1} <= ${#all[@]})) || { echo "only ${#all[@]} database cores in DB_CORES, $1 asked" >&2; exit 1; }
  local IFS=,
  echo "${all[*]:0:$1}"
}

cpu_list() {
  local part
  local -a out=()
  for part in ${1//,/ }; do
    if [[ "$part" == *-* ]]; then
      out+=($(seq "${part%-*}" "${part#*-}"))
    else
      out+=("$part")
    fi
  done
  local IFS=,
  echo "${out[*]}"
}

DOCKER_CPUS_FILE="${DOCKER_CPUS_FILE:-/sys/fs/cgroup/system.slice/cpuset.cpus.effective}"

assert_cores_available() {
  is_dry_run && return
  [[ -r "$DOCKER_CPUS_FILE" ]] || return 0
  local available core
  available=",$(cpu_list "$(<"$DOCKER_CPUS_FILE")"),"
  for core in $DB_CORES ${BENCH_CPUSET//,/ }; do
    [[ "$available" == *",$core,"* ]] || {
      echo "core $core is not available to Docker: $DOCKER_CPUS_FILE has $(<"$DOCKER_CPUS_FILE")"
      exit 1
    }
  done
}

DB_CPUS="${DB_CPUS:-2}"
DB_CPUSET="${DB_CPUSET:-$(cores "$DB_CPUS")}"
export DB_CPUS DB_CPUSET
assert_cores_available

check_cores() {
  local expected actual service pid
  expected="$(cpu_list "$1")"
  for service in mysql mongo; do
    pid="$(docker inspect "reldoc-movies-$service-1" --format '{{.State.Pid}}')"
    actual="$(cpu_list "$(<"/sys/fs/cgroup$(cut -d: -f3 "/proc/$pid/cgroup")/cpuset.cpus.effective")")"
    echo "$service on CPUs $actual"
    [[ "$actual" == "$expected" ]] || { echo "$service is on $actual, not $expected"; exit 1; }
  done
}

assert_client_apart() {
  local cpuset="$1" core
  for core in ${BENCH_CPUSET//,/ }; do
    [[ ",$cpuset," != *",$core,"* ]] || { echo "core $core is the client's and the databases'"; exit 1; }
  done
}

on_cores() {
  local count="$1" cpuset
  shift
  cpuset="$(cores "$count")" || exit 1
  assert_client_apart "$cpuset"
  DB_CPUS="$count" DB_CPUSET="$cpuset" "$@"
  check_cores "$cpuset"
}
