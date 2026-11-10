# Architecture overview

`reldoc` is one Python package, `src/reldoc/`, split into layers. Each layer may use the layers
below it, never those above. The order is not a convention: `lint-imports` checks it on every
`make check` (see [import rules](import-rules.md)).

## The layers, top to bottom

```mermaid
graph TD
    console["console<br/>the reldoc command"]
    benchmark["benchmark<br/>measurements and reports"]
    bootstrap["bootstrap<br/>wires the concrete classes"]
    ingestion["ingestion<br/>loads, verifies"]
    tuning["tuning<br/>indexes, stored average, plans"]
    workload["workload<br/>R1–R10, W1–W4, per database"]
    domains["catalog · credits · ratings<br/>the three data domains"]
    etl["framework.etl<br/>generic ETL"]
    infra["framework.infrastructure<br/>connections, health"]
    core["framework.core<br/>config, errors, files, logs"]

    console --> benchmark --> bootstrap
    bootstrap --> ingestion & tuning
    ingestion & tuning --> workload --> domains --> etl --> infra --> core
    extras["extras<br/>beyond the assignment"] -.->|uses the core| benchmark
    console -.->|registers| extras
```

Arrows point to what a layer may import. `ingestion` and `tuning` sit side by side and do not
know each other; so do `catalog`, `credits` and `ratings`.

| Package | Owns | Why it sits there |
|---|---|---|
| [`framework/core`](../../src/reldoc/framework/core/) | settings, errors, logging, JSON files and record names | everything needs it, it needs nothing |
| [`framework/infrastructure`](../../src/reldoc/framework/infrastructure/) | MySQL and MongoDB connections, health checks | talking to the databases, the same way for both |
| [`framework/etl`](../../src/reldoc/framework/etl/) | extract, quality gates, transform, Parquet, the `ILoader` contract, the pipeline and its manifest | a generic ETL that knows nothing about movies |
| [`catalog`](../../src/reldoc/catalog/), [`credits`](../../src/reldoc/credits/), [`ratings`](../../src/reldoc/ratings/) | each source's ETL steps, its MySQL tables and its Mongo collections | one domain each; they never import each other |
| [`workload`](../../src/reldoc/workload/) | the reads R1–R10 and writes W1–W4 behind one contract, a MySQL and a Mongo implementation | the operations the study measures |
| [`ingestion`](../../src/reldoc/ingestion/) | the two loaders, the full ETL factory, the verify | first layer allowed to know all three domains |
| [`tuning`](../../src/reldoc/tuning/) | index groups, the stored average, execution plans | what can make each database faster |
| [`bootstrap`](../../src/reldoc/bootstrap/) | `Workbench` and one engine kit per database | the composition root: the only place that creates concrete classes |
| [`benchmark`](../../src/reldoc/benchmark/) | timing, answers, concurrency, states, storage, summary | measurements, each with its JSON report |
| [`console`](../../src/reldoc/console/) | the commands of the `reldoc` CLI | translates arguments into calls, results into text |
| [`extras`](../../src/reldoc/extras/) | everything beyond the assignment, in the same folder layout | see [core vs extras](core-vs-extras.md) |

Each package's `__init__.py` has a short *What / Why* docstring; it is the first thing to read
before opening its classes. The deep dive into each layer is in [4-layers](../4-layers/).

## Component view

The layers above say what may import what. This view shows what talks to what at run time,
from a command down to the databases.

```mermaid
flowchart TD
    IN(["entry: reldoc command<br/>run by a make target in bench"]):::entry
    IN --> K["Kernel<br/>loads Settings, logging"]
    K --> CD["data commands<br/>etl, verify, doctor, schema-sql, schema-mongo"]
    K --> CM["measure commands<br/>time, answers, storage, bench-concurrency,<br/>bench-indexes, bench-improvements, summary"]
    K --> CT["tuning commands<br/>optimize, plans"]
    K -.-> CX["extras commands<br/>bench-ingest, settle,<br/>lost-update, preflight"]

    CD & CM & CT & CX --> WB["Workbench<br/>bootstrap"]
    WB --> KM["MySQLEngineKit"]
    WB --> KG["MongoEngineKit"]

    KM & KG --> STORE["store: IProbedStore<br/>reader + writer + probe"]
    KM & KG --> IDX["index manager: IIndexManager"]
    KM & KG --> AVG["stored average: IStoredAverage"]
    CD --> PIPE["PipelineFactory + Pipeline<br/>MySQLLoader, MongoLoader"]
    CD --> VER["DatabaseVerifier"]
    CM --> MEAS["measurements: IMeasurement<br/>QueryTimingMeasurement, QueryAnswers, ..."]
    MEAS --> STORE
    MEAS --> REP["MeasurementReport"]

    STORE & IDX & AVG & PIPE & VER --> DBS[("MySQL and MongoDB")]
    REP --> OUT1(["exit: data/manifests/*.json"]):::exit
    CM --> OUT2(["exit: data/results/*.md"]):::exit
    DBS --> OUT3(["exit: database state"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- Every command reaches the databases through the
  [`Workbench`](../../src/reldoc/bootstrap/Workbench.py). Each engine kit
  ([`MySQLEngineKit`](../../src/reldoc/bootstrap/MySQLEngineKit.py),
  [`MongoEngineKit`](../../src/reldoc/bootstrap/MongoEngineKit.py)) builds that database's store,
  index manager and stored average behind the same contracts.
- Above the kits, nothing names a database. The same measurement code runs on both.
- The order in which these pieces are called, path by path, is in [code flow](code-flow.md).
  Where the containers run is in [deployment](deployment.md).

## Two things the layering buys

- **Same code for both databases.** The benchmark only knows the workload contract
  (`IProbedStore`), never `MySQLMovieStore` or `MongoMovieStore`. A measurement cannot treat one
  database differently by accident.
- **Testable without databases.** Because only `bootstrap` creates concrete classes, every other
  layer receives its dependencies and the unit tests pass fakes instead.

## How it runs

```mermaid
graph LR
    make(["entry: make target"]):::entry --> compose["docker compose run bench"]
    compose --> cli["reldoc command"]
    cli --> kernel["Kernel picks the command"]
    kernel --> wb["Workbench: MySQL + MongoDB"]
    wb --> out(["exit: report, results, exit code"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- **Entry point.** `reldoc = "reldoc.console:run"` in
  [`pyproject.toml`](../../pyproject.toml). `run()` hands the arguments to
  [`Kernel`](../../src/reldoc/console/Kernel.py), which loads the `Settings`, sets up logging and
  runs the chosen command from `COMMANDS` in [`console/__init__.py`](../../src/reldoc/console/__init__.py).
- **Containers.** [`compose.yaml`](../../compose.yaml) starts `mysql` and `mongo`; the `bench`
  service (profile `tools`) is where `reldoc` runs, next to the databases, with its own CPU set.
- **Make.** Every target lives in [`make/`](../../make/), one file per area (`time` is in
  `make/measure.mk`), and is a thin call: `make time` runs
  `docker compose run --rm bench reldoc time`. `make help` lists them; the run levels chain them
  (see [run levels](../3-data-flow/run-levels.md)).

## Read next

- [Code flow](code-flow.md): the main commands, class by class.
- [Deployment](deployment.md): the containers, ports and CPU sets.
- [Conventions](conventions.md): how classes and folders are named.
- [Import rules](import-rules.md): the four contracts that keep this diagram true.
- [Data flow](../3-data-flow/pipeline.md): what happens to the data, end to end.
