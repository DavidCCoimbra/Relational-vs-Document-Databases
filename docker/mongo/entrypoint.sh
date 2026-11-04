#!/bin/sh
set -eu

: "${MONGO_REPLICA_KEY:?MONGO_REPLICA_KEY missing: run make env}"

printf '%s' "$MONGO_REPLICA_KEY" > /etc/mongo-keyfile
chmod 400 /etc/mongo-keyfile
chown mongodb:mongodb /etc/mongo-keyfile

exec docker-entrypoint.sh mongod "$@"
