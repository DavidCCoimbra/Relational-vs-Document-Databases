# Framework

The reusable base of the project. It knows nothing about movies: it covers configuration,
errors, files, a generic ETL and the connections to both databases. The comparison rules
(same limits, same checks, same evidence) are written once here, so MySQL and MongoDB are
always treated the same way.

Code: [`src/reldoc/framework/`](../../src/reldoc/framework/)

## Main pieces

**core**: imported by every layer, and depends on nothing in the project.
- [`config/`](../../src/reldoc/framework/core/config/): `Settings` holds three sections
  (`app`, `mysql`, `mongo`). It reads the environment, then `.env`, then the defaults.
  - `AppSettings` uses the `RELDOC_` prefix. It holds the data folders, the seeds, the data
    level, the batch sizes, the workers, the code version, and the session name.
  - The enums: `Target` (the two databases) and `DataLevel` (100k, 1m, 10m, full).
- [`files/`](../../src/reldoc/framework/core/files/):
  - `JsonFile` saves a dict as indented JSON.
  - `RecordName` puts the UTC time first (`2026_11_04_213835_time-100k`).
- [`errors/`](../../src/reldoc/framework/core/errors/): `ReldocError` is the root. Below it sit
  `PipelineError` (with `QualityGateError`) and `ServiceUnavailableError`.
- [`bench/Stopwatch`](../../src/reldoc/framework/core/bench/Stopwatch.py) is the timer every
  measurement uses.

**etl**: the generic pipeline. The domains plug into it.
- [`contracts/`](../../src/reldoc/framework/etl/contracts/): the interfaces.
  - `IExtractor` reads a raw source.
  - `ITransformer` is a pure function, tables in and tables out.
  - `ILoader` loads into one database.
  - `TableSet` is the named tables that flow between the stages.
- [`pipeline/`](../../src/reldoc/framework/etl/pipeline/): `Pipeline` runs the stages.
  `PipelineStage` chooses between `transform` and `load`.
- [`quality/`](../../src/reldoc/framework/etl/quality/): checks on one table (not empty, row
  count, unique key, not null, referential integrity). A `QualityGate` runs a list of them.
- [`parquet/`](../../src/reldoc/framework/etl/parquet/): `ParquetStore` keeps one file per
  table and replaces the whole set or nothing.
- [`batches/`](../../src/reldoc/framework/etl/batches/): `BatchWriter` writes level by level,
  in batches, on one or more threads.
- [`manifest/`](../../src/reldoc/framework/etl/manifest/): `RunManifestDto` records each run
  (inputs and their hashes, gates, artifacts, loads, library versions, status).
- [`steps/`](../../src/reldoc/framework/etl/steps/):
  - `KeepTablesTransformer` keeps only the final tables.
  - `DriverRows` turns a table into plain Python rows.

**infrastructure**: talking to the databases.
- [`connections/`](../../src/reldoc/framework/infrastructure/connections/): `ConnectionBase`
  opens a resource once and always closes it. There is one subclass per database:
  - `MySQLConnection` holds a SQLAlchemy engine and the shared table `metadata`;
  - `MongoConnection` holds a client on the replica set.
- [`health/`](../../src/reldoc/framework/infrastructure/health/): the smallest request to each
  database, timed. A database that is down shows as unhealthy instead of crashing.
- [`servers/`](../../src/reldoc/framework/infrastructure/servers/): what each server reports
  about its durability, its cache and its background work. Saved around each measurement.

## How it flows

```mermaid
flowchart LR
  E[IExtractor per source] --> RG[raw gate]
  RG --> T[ITransformer chain]
  T --> CG[clean gate]
  CG --> P[(Parquet set)]
  P --> L1[ILoader MySQL]
  P --> L2[ILoader MongoDB]
  L1 & L2 --> M[manifest JSON]
```

For each loader, `Pipeline._load` runs these steps in order:
1. `prepare` creates the schema and plans the rows.
2. A garbage collection runs, so it never lands inside the timed part.
3. `load` writes the rows, timed by the `Stopwatch`.
4. `count` is compared with `expected_counts`.
5. If the counts match, `finish` runs, outside the timed part.

The order of the databases rotates in each round, so neither always loads first.

## Design choices and why

- **The stages split at the Parquet set.** `LOAD` can repeat from the same files as many times
  as a benchmark needs, without extracting again. Even in a full run the loaders read back from
  Parquet, so they always get the same types.
- **The manifest is always written**, also when a run fails. It is the evidence that the run
  can be reproduced.
- **Only `load` is timed.** Building the schema, planning the rows, counting and `finish` are
  outside the timed part, so the time is the writes alone.
- **Same batching for both databases.** `BatchWriter` writes the levels in foreign-key order. A
  level starts only when the previous one ends. Inside a level the batches share one queue on
  `workers` threads; threads are enough because the work is waiting on the database.
- **Settings are immutable.** They are validated at start-up, so a run never changes its
  configuration halfway.
- **Same connection rules for both databases.**
  - Both get the same pool size.
  - MongoDB writes with an explicit write concern (`majority` with journal when durable).
  - MySQL has an engine for explicit transactions and an autocommit engine for single
    statements, so no extra round trips.

## Where to look when something breaks

| Symptom | Look at |
|---|---|
| A setting is ignored | `.env` and the `RELDOC_` prefix in [`AppSettings`](../../src/reldoc/framework/core/config/AppSettings.py); in Docker, the `bench` environment in `compose.yaml` |
| The ETL stops with `QualityGateError` | the gate report in the manifest under `data/manifests/*_etl_*.json` |
| `wrong counts in 'mysql'` | [`Pipeline._load`](../../src/reldoc/framework/etl/pipeline/Pipeline.py), then the loader's plan in [ingestion](ingestion.md) |
| A database is reported as unhealthy | `make doctor`, then [`health/`](../../src/reldoc/framework/infrastructure/health/) |
| Files out of order | [`RecordName`](../../src/reldoc/framework/core/files/RecordName.py) |

Related: [pipeline](../3-data-flow/pipeline.md), [reports](../3-data-flow/reports.md),
[import rules](../2-architecture/import-rules.md).
