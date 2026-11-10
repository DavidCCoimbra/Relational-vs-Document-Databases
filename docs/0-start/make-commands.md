# The make commands

Everything in this project starts with `make <command>` in a terminal at the project root.
`make` reads the [`Makefile`](../../Makefile): each command is a short recipe of Docker and
Python calls, so you never need to type those yourself.

The root Makefile is short. The targets live in [`make/`](../../make/), one file per area:
`setup.mk`, `data.mk`, `run.mk`, `measure.mk`, `quality.mk`, `report.mk` and `extras.mk`.
`make` or `make help` lists the essential commands; `make help-all` lists all of them, by area.

## How a command reaches the code

```mermaid
flowchart LR
    IN(["you: make time ARGS=--optimized"]):::entry --> MK["make/*.mk recipe"]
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
- A few settings are plain variables instead: `FRESH=1`, `ROUNDS=5`.

## First time, in order

| Step | Command | What it does |
|---|---|---|
| 1 | `make env` | creates `.env` from `.env.example`, with random passwords; never replaces an existing one |
| 2 | `make install` | installs the Python dependencies on the host (for `make check` and the editor) |
| 3 | `make data` | downloads the movies and the world cities from Kaggle, then checks their hashes; needs a Kaggle token (see "Getting the data" in the README) |
| 4 | `make build` | builds the `bench` image |
| 5 | `make level-0` | only what the assignment asks: rebuild and verify, then the time of every read and write before and after optimizing, 30 runs each, no answers check; about 6 min |
| 6 | `make level-1` | runs the whole class demo (see below) |

## Run a level: the recommended way

A level runs many commands in order, as one **session**, and leaves the results in
`data/results/`. See [run levels](../3-data-flow/run-levels.md).

| Command | What it answers | Time |
|---|---|---|
| `make level-1` | does it work, and what does each query cost? Rebuild, verify, compare answers, time, optimize, compare and time again | minutes |
| `make level-2` | everything the assignment asks: plans, storage, concurrency, the cost of each index group, before and after | ~1 h |
| `make level-3` … `level-5` | extras on Linux: fair method, loading (sequential against parallel), robustness (another seed, durability) | 35 min to 3.5 h each |
| `make level-full` | every level, 1 to 5, one after the other; a stop resumes at the level that did not finish; `MAX=2` stops after level 2 | many hours |
| `make status` | where the running (or latest) level is: a progress bar, the step now, elapsed and time left; read-only, so run it in a second terminal; `SESSION=<name>` picks another session | instant |

| Variable | Effect |
|---|---|
| `FRESH=1` | starts a new session even if the last one stopped halfway (by default it resumes it) |
| `RUNS=N` | the measured runs of every timing in the level (even number); default 10 in level 0, 30 in level 1, 100 from level 2 |

`make summary` rebuilds the readable results at any time. It takes
`ARGS="--session <name>"` to pick another session and `--out <path>` to choose where to write.

## Start, stop, clean

| Command | What it does | Data lost |
|---|---|---|
| `make up` | starts MySQL and MongoDB and waits until both are healthy | none |
| `make down` | stops every container | none, the volumes stay |
| `make reset-databases` | deletes MySQL and MongoDB with their data | the databases |
| `make reset` | deletes every container and every volume | the databases |
| `make clean` | deletes the records of every run: manifests, results, code archives, logs | the reports, not the data |
| `make doctor` | checks both connections from inside the network | none |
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
| `make schemas` | writes the creation scripts from the code: `schemas/sql/schema.sql` (MySQL) and `schemas/mongo/collections.js` (MongoDB, runs in `mongosh`) | |

The ETL itself (`reldoc etl`) also takes `--parallel N` (4 workers if N is omitted).

## Workload and measurements

| Command | What it does | `ARGS` flags |
|---|---|---|
| `make answers` | runs R1–R10 once in each database and compares the results; fails if any differ | `--optimized`, `--out <file.md>` |
| `make time` | the time of each query and write, one call at a time | `--optimized`, `--runs N` (even, default 30), `--warmup N` (default 3), `--detailed` (database CPU and rows per call) |
| `make optimize` | puts the final indexes and improvements in place | `--off` goes back to the baseline; `--groups 1 2 3 4 5 6` applies other index groups |
| `make plans` | saves the execution plans of R1–R10 | `--label baseline`, `--optimized` |
| `make storage` | saves the size of data and indexes | `--label baseline` |
| `make bench-concurrency` | many clients at once against both databases | `--clients 1 4 16`, `--duration S`, `--blocks N` (even), `--pause S`, `--read-share 0` (writes only), `--optimized` |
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

## Report

| Command | What it does |
|---|---|
| `make paper` | compiles [`report/report.tex`](../../report/report.tex) to `report/report.pdf`, in a TeX Live container |

## Extras

Beyond the assignment, see [core vs extras](../2-architecture/core-vs-extras.md):
`bench-batches`, `bench-ingest`, `settle`, `lost-update`, `preflight`. Each lists its own flags with
`make shell` and then `reldoc <command> --help`.

## When in doubt

- Every command inside `bench` explains its flags: `make shell`, then `reldoc <command> --help`.
- Nothing runs against the databases until `make up` (the levels and `rebuild` start them).
- The only commands that delete data are `reset-databases`, `reset`, `rebuild` and every level,
  which rebuilds from scratch by design.
