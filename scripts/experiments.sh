#!/usr/bin/env bash
# Three experiments outside the main measurement, each resumable like it (ADR 0022):
#   drift       the same cell again and again after a fresh load, then after a restart: does a
#               database get faster as it settles, and how cold is a restarted one?
#   durability  only writes, with each layer of durability turned off in turn: what does it cost?
#   bulk-load   the MySQL load as is, with its checks off, and with its foreign keys added at the
#               end: what the usual bulk-load tricks are worth (the main result keeps every check)
# Every report saves what the databases said about their cache and durability around each run.
set -euo pipefail
cd "$(dirname "$0")/.."

EXPERIMENT="${1:?usage: experiments.sh drift|durability|bulk-load}"
SESSION_PREFIX="$EXPERIMENT"
source scripts/lib/measure.sh

CELL="--clients 8 --duration 30 --blocks 2"
WRITES="--clients 1 8 --read-share 0 --duration 30 --blocks 4"

drift() {
  step 01-rebuild make rebuild
  step 02-preflight make preflight
  for sample in 1 2 3 4 5 6 7 8; do
    step "1${sample}-after-load" make bench-concurrency ARGS="$CELL"
  done
  step 20-restart restart_databases
  for sample in 1 2 3; do
    step "3${sample}-after-restart" make bench-concurrency ARGS="$CELL"
  done
  step 40-verify make verify
}

restart_databases() { # keeps the data, empties the caches
  docker compose restart mysql mongo
  docker compose up --detach --wait mysql mongo redis
}

durability() {
  step 01-rebuild make rebuild
  step 02-preflight make preflight
  step 03-settle make settle  # every load settles before measuring (ADR 0024)
  # `docker compose run` recreates MySQL when its flags change, so each step sets its own.
  step 10-full make bench-concurrency ARGS="$WRITES"
  step 20-no-binlog env MYSQL_BINLOG=--disable-log-bin make bench-concurrency ARGS="$WRITES"
  step 30-relaxed env MYSQL_BINLOG=--disable-log-bin MYSQL_FLUSH_AT_COMMIT=2 \
    MONGO_DURABLE_WRITES=false make bench-concurrency ARGS="$WRITES"
  step 40-back-to-full docker compose up --detach --wait mysql mongo redis
  step 41-verify make verify
}

bulk_load() {
  step 01-rebuild make rebuild
  step 02-preflight make preflight
  step 10-ingest make bench-ingest ARGS="--mysql-bulk --blocks 6"
  step 20-rebuild make rebuild  # the last load may have been any of the tricks
  step 21-verify make verify
}

docker_check
step 00-build make build
case "$EXPERIMENT" in
  drift) drift ;;
  durability) durability ;;
  bulk-load) bulk_load ;;
  *) echo "unknown experiment: $EXPERIMENT"; exit 1 ;;
esac
log "finished"
