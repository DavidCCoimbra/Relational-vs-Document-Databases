# The make commands

Everything in this project starts with `make <command>` in a terminal at the project root.
`make` reads the [`Makefile`](../../Makefile): each command is a short recipe of Docker and
Python calls, so you never need to type those yourself.

`make` or `make help` lists the essential commands; `make help-all` lists all of them.

## How a command reaches the code

```mermaid
flowchart LR
    IN(["you: make time ARGS=--optimized"]):::entry --> MK[Makefile recipe]
    MK --> DC["docker compose run --rm bench"]
    DC --> CLI["reldoc time --optimized<br/>(inside the bench container)"]
    CLI --> DB[(MySQL and MongoDB)]
    CLI --> OUT(["report in data/manifests/<br/>printed table"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- Most commands run inside **`bench`**, a container with Python and the project installed. It
  reaches the databases over the Docker network, so the host only needs Docker and `make`.
- **`ARGS="..."`** passes flags to the command inside: `make time ARGS="--optimized --runs 10"`.
- A few settings are plain variables instead: `FRESH=1`, `MONITORING=1`, `ROUNDS=5`.

## First time, in order

| Step | Command | What it does |
|---|---|---|
| 1 | `make env` | creates `.env` from `.env.example`, with random passwords; never replaces an existing one |
| 2 | `make install` | installs the Python dependencies on the host (for `make check` and the editor) |
| 3 | `make data` | downloads the movies and the world cities from Kaggle, then checks their hashes; needs a Kaggle token (see "Getting the data" in the README) |
| 4 | `make build` | builds the `bench` image |
| 5 | `make level-0` | only what the assignment asks: rebuild and verify, then the time of every read and write before and after optimizing, 10 runs each, no answers check or figures | ~4 min |
| `make level-1` | runs the whole class demo (see below) |

## Run a level: the recommended way

A level runs many commands in order, as one **session**, and leaves the results in
`data/results/`. See [run levels](../3-data-flow/run-levels.md).

| Command | What it answers | Time |
|---|---|---|
| `make level-1` | does it work, and what does each query cost? Rebuild, verify, compare answers, time, optimize, compare and time again | minutes |
| `make level-2` | everything the assignment asks: plans, storage, concurrency, the cost of each index group, before and after | ~1 h |
| `make level-3` … `level-6` | extras on Linux: fair method, each engine at its best, robustness, scale | hours |
| `make level-full` | every level, 1 to 6, one after the other; a stop resumes at the level that did not finish; `MAX=5` stops after level 5 | days |

| Variable | Effect |
|---|---|
| `FRESH=1` | starts a new session even if the last one stopped halfway (by default it resumes it) |
| `RUNS=N` | the measured runs of every timing in the level (even number); default 10 in level 0, 30 in level 1, 100 from level 2 |
| `MONITORING=1` | levels 1 and 2 only: starts Grafana at http://localhost:3000 to watch the run; the results are marked "not official" |

`make ui` opens every session in a browser app at http://localhost:8501 (`make ui-down` stops
it): query times before and after, the answers side by side, verify and the load, each step's
log, two sessions compared (with what changed in the code), one query across sessions, the level 2
measurements, a playground that runs any read with your inputs in both databases (with the exact
SQL and MongoDB command each received, and its plan), and a movie and a user read live from both
databases. Each session downloads as a ZIP, and its times as CSV. It also explains the project:
"How it works" walks a command through the layers with its real code, "Docs" shows these pages
with their diagrams drawn, and "UML" draws each package's classes, read from the code. `make summary` and `make figures` rebuild the readable results at any time. Both take
`ARGS="--session <name>"` to pick another session and `--out <path>` to choose where to write.

## Start, stop, clean

| Command | What it does | Data lost |
|---|---|---|
| `make up` | starts MySQL and MongoDB and waits until both are healthy | none |
| `make down` | stops every container | none, the volumes stay |
| `make reset-databases` | deletes MySQL and MongoDB with their data; the monitoring keeps running | the databases |
| `make reset` | deletes every container and every volume | the databases and the monitoring |
| `make clean` | deletes the records of every run: manifests, results, code archives, logs | the reports, not the data |
| `make doctor` | checks both connections from inside the network; `ARGS=--redis` also checks Redis | none |
| `make shell` | opens a shell in the `bench` container | none |
| `make logs` | follows the containers' logs | none |

## Data: ETL and verification

| Command | What it does | Flags |
|---|---|---|
| `make rebuild` | empty databases, then the whole ETL (Parquet, both loads), then `verify` | |
| `make transform` | only the Parquet files | |
| `make load` | only the loads, from the existing Parquet | `ROUNDS=5` repeats them, in rotating order |
| `make verify` | compares the contents of both databases: 13 checks, from the counts to every rating of 200 movies | |
| `make data-check` | checks that the CSVs are exactly the project's | |
| `make sql` | writes `sql/schema.sql` from the tables in the code | |

The ETL itself (`reldoc etl`) also takes `--parallel N` (4 workers if N is omitted).

## Workload and measurements

| Command | What it does | `ARGS` flags |
|---|---|---|
| `make answers` | runs R1–R9 once in each database and compares the results; fails if any differ | `--optimized`, `--out <file.md>` |
| `make time` | the time of each query and write, one call at a time | `--optimized`, `--runs N` (even, default 30), `--warmup N` (default 3), `--detailed` (database CPU and rows per call) |
| `make optimize` | puts the final indexes and improvements in place | `--off` goes back to the baseline |
| `make plans` | saves the execution plans of R1–R9 | `--label baseline`, `--optimized` |
| `make storage` | saves the size of data and indexes | `--label baseline` |
| `make bench-concurrency` | many clients at once against both databases | `--clients 1 4 16`, `--duration S`, `--blocks N` (even), `--pause S`, `--read-share 0` (writes only), `--optimized`, `--metrics` (live to Prometheus, not official) |
| `make bench-indexes` | the same workload with each index group alone | `--groups 1 2`, plus the flags above and `--warmup S`, `--catalog-writes N` |
| `make bench-improvements` | the same, with each improvement alone | as `bench-indexes`, without `--groups` |
| `make rebuild-optimized` | `rebuild`, then `optimize` | |

**Before and after**, by hand: `make time`, `make optimize`, `make time ARGS=--optimized`.
Use `--optimized` only after `make optimize`: it makes the code read the stored average, which
only exists after optimizing.

## Quality

| Command | What it does |
|---|---|
| `make format` | formats the code and applies the automatic fixes |
| `make check` | format check, lint, strict types, import rules and the unit tests; run it before every commit |
| `make coverage` | the unit tests with the lines they do not reach |
| `make test-integration` | the tests that need the databases up (`make up` first) |

## Extras

Beyond the assignment, see [core vs extras](../2-architecture/core-vs-extras.md):
`up-redis`, `up-obs` / `down-obs` (Prometheus and Grafana), `bench-ingest`, `bench-thresholds`,
`bench-index-builds`, `settle`, `lost-update`, `preflight`. Each lists its own flags with
`make shell` and then `reldoc <command> --help`.

## When in doubt

- Every command inside `bench` explains its flags: `make shell`, then `reldoc <command> --help`.
- Nothing runs against the databases until `make up` (the levels and `rebuild` start them).
- The only commands that delete data are `reset-databases`, `reset`, `rebuild` and every level,
  which rebuilds from scratch by design.
