# Console and bootstrap

The two thinnest layers, at the top. **Bootstrap** creates the concrete classes and wires them
together. **Console** turns a terminal command into a call into that wiring, and the result back
into text. Neither does any of the real work.

Code: [`src/reldoc/console/`](../../src/reldoc/console/),
[`src/reldoc/bootstrap/`](../../src/reldoc/bootstrap/)

## Main pieces

**Bootstrap**: the composition root.
- [`Workbench`](../../src/reldoc/bootstrap/Workbench.py) holds both databases side by side, with
  the same pool size, and closes everything it opened.
  - `set_optimized` applies the final design: the kept index groups plus the stored average.
  - `capture_plans` saves the execution plans of the queries.
- [`EngineKitBase`](../../src/reldoc/bootstrap/abstracts/EngineKitBase.py) is the factory of
  everything one database needs: the store, the loader, the index manager, the stored average,
  the query plans and the server state.
- [`MySQLEngineKit`](../../src/reldoc/bootstrap/MySQLEngineKit.py) and
  [`MongoEngineKit`](../../src/reldoc/bootstrap/MongoEngineKit.py) are that factory for each
  database. The MySQL store gets two engines: one for explicit transactions and one in
  autocommit for single statements.
- [`Bootstrap`](../../src/reldoc/bootstrap/Bootstrap.py) builds single pieces outside the
  console, for tests and scripts.

**Console**: the `reldoc` command (entry point `reldoc.console:run` in `pyproject.toml`).
- [`Kernel`](../../src/reldoc/console/Kernel.py) parses the arguments, loads `Settings`, sets up
  the logging and runs the chosen command.
- [`CommandBase`](../../src/reldoc/console/abstracts/CommandBase.py): each command declares a
  `name`, a `help` and its arguments, and implements `run`, which returns the exit code.
- [`COMMANDS`](../../src/reldoc/console/__init__.py) is the one list of registered commands.

| Group | Command | What it does |
|---|---|---|
| [data](../../src/reldoc/console/data/) | `doctor` | health of MySQL and MongoDB (`--redis` for the extra cache) |
| | `etl` | the pipeline; `--stage`, `--rounds`, `--parallel` |
| | `verify` | the 13 equivalence checks |
| | `schema-sql` | the MySQL schema as SQL |
| [measure](../../src/reldoc/console/measure/) | `time` | each query and write, one call at a time |
| | `answers` | each query once in both databases, answers compared |
| | `storage` | data and index sizes |
| | `bench-concurrency` | concurrent clients |
| | `bench-indexes`, `bench-improvements` | one index group or improvement at a time |
| | `summary`, `figures` | the results of a session as Markdown and charts |
| [tuning](../../src/reldoc/console/tuning/) | `indexes` | leave exactly these index groups |
| | `optimize` | apply (or `--off` remove) the final design |
| | `plans` | save the execution plans of R1 to R9 |

The extras (`sample-check`, `preflight`, `bench-ingest`, `bench-thresholds`, `settle`,
`bench-index-builds`, `lost-update`) live in
[`reldoc.extras.console`](../../src/reldoc/extras/console/). They are registered in the same
list, because the console is the only part of the core that may know the extras.

## How it flows: from `make` to a command

```mermaid
flowchart LR
  M["make time ARGS=--optimized"] --> C["docker compose run --rm bench"]
  C --> R["reldoc time --optimized"]
  R --> K[Kernel: parse, Settings.load, logging]
  K --> T[TimeCommand.run]
  T --> W[Workbench: both kits]
  W --> X[measurement in benchmark/]
```

- Every `make` target that talks to a database runs inside the `bench` container
  (`BENCH := docker compose run --rm bench` in the [`Makefile`](../../Makefile)).
  It is on the compose network, so it reaches `mysql` and `mongo` by name.
- `src/`, `tests/` and `data/` are mounted into the container. A code change takes effect on the
  next command, without `make build`. Rebuild only when the dependencies change.
- The container gets its settings from `.env`, plus the variables in the `bench` service of
  [`compose.yaml`](../../compose.yaml): the level, the seeds, the session, the code version and
  the batch sizes.

## Design choices and why

- **Commands are thin.** They translate arguments into calls and results into text, so all the
  logic can be tested and reused without a terminal.
- **One composition root.** No layer creates its own dependencies, so each can be tested with
  fakes. Bootstrap sits above the domains and below the console.
- **Both databases always go through a `Workbench`.** They get the same pool size and the same
  lifecycle, so neither is helped by how it was opened.
- **Exit codes mean something.** `verify` and `answers` return 1 when anything differs. The run
  levels stop there instead of measuring data that is not equal.

## Where to look when something breaks

| Symptom | Look at |
|---|---|
| `reldoc: invalid choice` | the command is missing from `COMMANDS` |
| Cannot reach `mysql` / `mongo` | run through `make` (the bench container), not from the host; `make doctor` |
| A change in the code has no effect | only dependencies need `make build`; check that the file is under `src/` |
| A setting differs inside the container | the `bench` environment in `compose.yaml` overrides `.env` |
| Connections left open | the command must use `with Workbench(...)` |

Related: [overview](../2-architecture/overview.md), [core vs extras](../2-architecture/core-vs-extras.md),
[run levels](../3-data-flow/run-levels.md).
