# Deployment

Everything runs in Docker Compose, from [`compose.yaml`](../../compose.yaml) (project
`reldoc-movies`). The two databases always run. The client and the monitoring start only when
asked, through compose profiles.

## The containers

```mermaid
flowchart LR
    IN(["entry: make target on the host<br/>make up, make time, make level-1"]):::entry
    ENV[".env<br/>passwords, ports, CPU sets"]

    subgraph host["Host: Mac with Docker Desktop, or Linux native engine"]
        subgraph net["compose network"]
            BENCH["bench<br/>profile tools<br/>python 3.13 + reldoc<br/>docker/bench/Dockerfile"]
            MYSQL[("mysql<br/>mysql:8.4.13<br/>InnoDB, utf8mb4_0900_bin")]
            MONGO[("mongo<br/>mongo:8.2.12<br/>replica set rs0, one node")]
            subgraph obs["profile observability"]
                MEXP["mysqld-exporter :9104"]
                GEXP["mongodb-exporter :9216"]
                CADV["cadvisor :8080"]
                PUSH["pushgateway :9091"]
                JAEGER["jaeger :16686"]
                PROM["prometheus"]
                GRAF["grafana"]
            end
            REDIS[("redis<br/>profile extras")]
        end
        VOLS[("volumes: mysql_data, mongo_data,<br/>prometheus_data, grafana_data")]
        DATA["./data mounted at /app/data<br/>./src and ./tests mounted too"]
    end

    IN --> BENCH
    ENV -.-> BENCH & MYSQL & MONGO
    BENCH -->|"mysql:3306"| MYSQL
    BENCH -->|"mongo:27017"| MONGO
    BENCH -.->|"extras only"| REDIS
    MEXP --> MYSQL
    GEXP --> MONGO
    PROM -->|scrapes| MEXP & GEXP & CADV
    BENCH -->|"pushes every second<br/>MONITORING=1"| PUSH
    PROM -->|"scrapes every 2 s"| PUSH
    BENCH -->|"traces, OTLP<br/>MONITORING=1"| JAEGER
    GRAF --> PROM
    MYSQL --- VOLS
    MONGO --- VOLS
    BENCH --- DATA

    DATA --> OUT1(["exit: data/manifests and data/results on the host"]):::exit
    MYSQL --> OUT2(["exit: 127.0.0.1:3306"]):::exit
    MONGO --> OUT3(["exit: 127.0.0.1:27017"]):::exit
    GRAF --> OUT4(["exit: localhost:3000 Grafana<br/>localhost:9090 Prometheus<br/>localhost:9091 Pushgateway"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Service | Profile | Role | Published port |
|---|---|---|---|
| `mysql` | always | the relational database | `127.0.0.1:3306` |
| `mongo` | always | the document database, a one-node replica set so transactions work | `127.0.0.1:27017` |
| `bench` | `tools` | where `reldoc` runs; started and removed for each command | none |
| `mysqld-exporter`, `mongodb-exporter`, `cadvisor`, `pushgateway`, `prometheus`, `grafana`, `jaeger` | `observability` | live monitoring, never part of an official result. The client pushes its metrics to the Pushgateway, because a `time` ends in seconds, before Prometheus would scrape it. Jaeger keeps each command as a trace through the layers | `9090`, `9091`, `3000`, `16686` |
| `redis` | `extras` | a planned cache, not part of the comparison | `127.0.0.1:6379` |

Every published port is bound to `127.0.0.1` only, so nothing is reachable from outside the
machine.

## How a make target reaches the code

```mermaid
flowchart LR
    IN(["entry: make time"]):::entry --> MK["Makefile<br/>BENCH = docker compose run --rm bench"]
    MK --> HC["waits for mysql and mongo<br/>to be healthy"]
    HC --> RUN["bench container<br/>reldoc time"]
    RUN --> OUT(["exit: report in ./data/manifests<br/>container removed"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- `make up` starts only `mysql` and `mongo` and waits for their health checks.
- `make build` builds the `bench` image. The source is also mounted, so a code change needs no
  rebuild.
- The Makefile exports `RELDOC_CODE_VERSION` (a hash of the code, from
  [`scripts/code_version.sh`](../../scripts/code_version.sh)) and the host's user id. Reports
  carry that version, and the files they write belong to you.
- `make up-obs` starts the observability profile; `make level-1 MONITORING=1` does it for you.
- `make up-redis` starts the extras profile.

## Fair resources

The databases share the limits in the `x-db-resources` block:
- `DB_CPUS`: CPUs, 2 by default;
- `DB_MEMORY`: memory, 4 GB by default;
- `DB_CACHE_GB`: the buffer pool and the WiredTiger cache, the same for both, 1 GB by default.

The containers can be pinned to separate cores, so the client never competes with the databases:

| Variable | Pins | On the i9-14900KF of the official runs (SMT off) |
|---|---|---|
| `DB_CORES` → `DB_CPUSET` | `mysql` and `mongo` | P-cores 0, 2, 4, 6 (the first 1, 2 or 4 of them) |
| `BENCH_CPUSET` | the `bench` client | P-cores 8, 10 |
| `AUX_CPUSET` | monitoring, Jaeger, the results app, Redis | E-cores 16–31 |

What measures runs on the fast P-cores, apart from what only watches, on the E-cores. P-cores 12
to 15 stay unused: they boost to 6.0 GHz, faster than the others, and one side on them would be
unfair. The Linux helpers in [`scripts/extras/lib/linux.sh`](../../scripts/extras/lib/linux.sh)
hold these defaults; another machine sets its own in `.env` (`lscpu -e` lists which CPUs are
which). They refuse a core that `BENCH_CPUSET` also uses, and check with `docker inspect` where
the databases actually ran. Levels 1 and 2 pin nothing: they run on any machine.

## Mac versus Linux

| | Mac, Docker Desktop | Linux, native engine |
|---|---|---|
| Levels | 1 and 2 | 1 to 6 |
| Databases | inside Docker Desktop's VM, sharing its CPUs with everything else | containers directly on the kernel, pinned to cores |
| Use | class, development, trends | the official measurements |

The Makefile sets `DOCKER_CONTEXT=default`, so commands use the native engine even if Docker
Desktop made itself the default. Levels 3 to 6 call `docker_check`, which stops if the context
is not `default` or Docker Desktop is running. Level 5 also compares Docker's bridge network
with host networking, using
[`docker/extras/compose.host-network.yaml`](../../docker/extras/compose.host-network.yaml).

## Secrets

`make env` creates `.env` from [`.env.example`](../../.env.example) and generates the passwords,
the exporter password and the Mongo replica key. Compose refuses to start without them. `.env`
is never committed.
