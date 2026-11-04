#!/usr/bin/env bash
# The whole measurement campaign, as if no data existed: the full protocol at 100k, then each
# larger level in turn. One command, resumable at every step: run it again and it continues from
# the first unfinished step of the first unfinished session.
#
#   make campaign                      # 100k, then 1m, 10m and full
#   make campaign LEVELS="100k 1m"     # only these, in this order
#
# At 100k: the main measurement (thresholds, ingestion, baseline, indexes, improvements, network,
# the final design on 1, 2 and 4 cores, R4 apart), the durability matrix and the bulk-load
# experiment. At each larger level: what depends on the data, with the 4-core point at
# 10m and full. Nothing here reads or writes .env.
#
# Expect about 11 h at 100k, 9 h at 1m, 18 h at 10m and two days at full. Check the machine first:
# turbo off, SMT off, governor performance, Docker Desktop closed, `make ci` green, disk free.
set -euo pipefail
cd "$(dirname "$0")/../.."

LEVELS="${LEVELS:-100k 1m 10m full}"
LOG="data/manifests/campaign.log"
mkdir -p data/manifests

say() { printf '%s  %s\n' "$(date -u +'%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$LOG"; }

say "campaign start: levels $LEVELS, code version $(scripts/code_version.sh)"
for level in $LEVELS; do
  case "$level" in
    100k)
      say "100k: main measurement"
      bash scripts/extras/final_measurement.sh
      say "100k: durability matrix"
      bash scripts/extras/experiments.sh durability
      say "100k: bulk-load experiment"
      bash scripts/extras/experiments.sh bulk-load
      ;;
    1m)
      say "1m: level measurement"
      bash scripts/extras/level_measurement.sh 1m
      ;;
    10m | full)
      say "$level: level measurement with the 4-core point"
      FOUR_CORES=1 bash scripts/extras/level_measurement.sh "$level"
      ;;
    *)
      say "not a level: $level"
      exit 1
      ;;
  esac
  say "$level: done"
done
say "campaign finished"
