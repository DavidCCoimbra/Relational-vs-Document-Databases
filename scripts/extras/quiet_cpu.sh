#!/usr/bin/env bash
# The CPU settings an official run expects (make preflight checks them): SMT off, turbo off and
# the performance governor; `restore` puts the defaults back. Linux only, needs sudo, lasts until
# the next reboot.
#
#   scripts/extras/quiet_cpu.sh quiet     # or: make cpu-quiet
#   scripts/extras/quiet_cpu.sh restore   # or: make cpu-restore
set -euo pipefail

CPU=/sys/devices/system/cpu
mode="${1:?usage: quiet_cpu.sh quiet|restore}"
[[ "$(uname -s)" == Linux ]] || { echo "only on Linux: macOS does not expose SMT or turbo"; exit 1; }

write() {
  if [[ -e "$1" ]]; then echo "$2" | sudo tee "$1" >/dev/null && echo "$1 = $2"; fi
}

case "$mode" in
  quiet) smt=off intel_no_turbo=1 amd_boost=0 governor=performance ;;
  restore) smt=on intel_no_turbo=0 amd_boost=1 governor=powersave ;;
  *) echo "usage: quiet_cpu.sh quiet|restore, got '$mode'" >&2; exit 1 ;;
esac

write "$CPU/smt/control" "$smt"
write "$CPU/intel_pstate/no_turbo" "$intel_no_turbo"
write "$CPU/cpufreq/boost" "$amd_boost"
for policy in "$CPU"/cpufreq/policy*; do
  cpus="$(cat "$policy/affected_cpus" 2>/dev/null || true)"
  [[ -n "$cpus" ]] || continue
  echo "$governor" | sudo tee "$policy/scaling_governor" >/dev/null
done
echo "governor = $governor"
echo "SMT now: $(cat "$CPU/smt/control" 2>/dev/null || echo unknown)"
