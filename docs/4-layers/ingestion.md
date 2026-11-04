# Ingestion

The first layer that knows all three domains at once. It assembles the full ETL, loads the same
Parquet set into MySQL and MongoDB the same way, and then proves that both databases hold the
same data.

Code: [`src/reldoc/ingestion/`](../../src/reldoc/ingestion/)

## Main pieces

- [`pipeline/PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py) builds
  the `Pipeline` from the settings:
  - four extractors (TMDB, TMDB credits, MovieLens, cities);
  - the transformer chain;
  - the raw gate (every raw table not empty);
  - the clean gate: unique keys, not-null columns, the six foreign keys, and the exact number of
    ratings for the level;
  - one loader per database.
- [`batch/`](../../src/reldoc/ingestion/batch/): what both loaders share.
  - `LoadPlanBase` splits the tables into three levels: independent (people, users,
    dictionaries), then movies, then dependent (ratings, credits, link tables).
  - `BatchLoaderBase` implements `ILoader` on top of `BatchWriter`.
- [`mysql/`](../../src/reldoc/ingestion/mysql/):
  - `MySQLLoader`;
  - `MySQLLoadPlan`, the order of the 13 tables;
  - `MySQLSchema`, every domain's tables in one metadata (also used by `make sql`);
  - `BulkLoad`, the bulk-load experiment.
- [`mongo/`](../../src/reldoc/ingestion/mongo/): `MongoLoader` and `MongoLoadPlan`, the five
  collections with their validators.
- [`verify/`](../../src/reldoc/ingestion/verify/): `DatabaseVerifier`, with one `IVerifyReader`
  per database. It produces a `VerifyReportDto` made of `VerifyCheckDto`s.

## How it flows

```mermaid
sequenceDiagram
  participant P as Pipeline
  participant L as Loader (MySQL or MongoDB)
  P->>L: prepare (drop, create schema, plan the levels)
  P->>L: load (timed: levels in order, batches inside a level)
  P->>L: count vs expected_counts
  P->>L: finish (untimed: statistics, free the plan)
  Note over P: then `make verify` compares both databases
```

**The loaders**
- `prepare` drops and recreates the schema:
  - MySQL: tables with their keys, checks and foreign keys;
  - MongoDB: each collection with its `$jsonSchema` validator, `strict` and `error`.
  It then builds the plan once; `expected_counts` reuses it.
- `load` writes the levels. MySQL inserts each batch in its own transaction; MongoDB uses
  `insert_many`.
- `finish` runs only after the counts match, and outside the timed part:
  - MySQL runs `ANALYZE TABLE` on every table;
  - MongoDB runs `planCacheClear` on every collection;
  - both drop the planned rows from memory.

  Without it, MySQL kept the statistics of empty tables, the first queries were planned badly,
  and the baseline times were inflated.
- Default batch sizes: 25,000 rows for MySQL and 50,000 documents for MongoDB when sequential;
  10,000 and 5,000 with parallel workers.

**`BulkLoad`** is an experiment beside the main result, never the default. The main load writes
into the final schema with every check on, as an application would.
- `checks-off` turns off foreign-key and unique checks in each writing session.
- `constraints-after` also creates the tables without foreign keys, then adds them at the end,
  inside the timed load. It uses one `ALTER TABLE` per table, because with checks on MySQL copies
  the table for each statement.

**The verify** (`make verify`, also at the end of `make rebuild`) runs 13 checks. Each database
is read on its own thread.

| Check | Compares |
|---|---|
| counts | rows or documents per entity |
| ratings per movie / per user | count and sum grouped from the ratings, MySQL vs MongoDB |
| movie / user totals vs ratings (×4) | the stored totals against the grouped ratings, in each database |
| 200 movies field by field | a seeded sample: scalars, genres, companies, keywords, cast, directors |
| ratings of the 200 movies | every rating: value and time to the second |
| credits of the 200 movies | every credit: person, type, character, order, department, job |
| user locations | every user's (longitude, latitude) |
| rating locations | the copy in each MongoDB rating vs its user |
| embedded subset | MongoDB `main_cast` equals the first 10 credits in page order; directors equal |

## Design choices and why

- **The same plan shape for both databases.** Both use three levels in foreign-key order and
  the same `BatchWriter`, so the load times compare like for like.
- **The counts are checked inside the pipeline.** A load that loses rows fails the run and is
  never recorded as a success.
- **Statistics are refreshed after the timed part.** Every query measurement starts from a
  database that knows its own data. The load time does not include work that a real import
  would also schedule apart.
- **The verify compares the data, not the queries.** Whether both databases *answer* the same
  is checked by `make answers` (see [benchmark](benchmark.md)).
- **Reader per database, one comparison.** Both readers return the same names and types, so the
  comparison is a plain equality and shows the first differing keys.

## Where to look when something breaks

| Symptom | Look at |
|---|---|
| `wrong counts in ...` after a load | the loader's `_plan` and the domain's `plan` / `Rows` |
| MySQL foreign-key error during load | `MySQLLoadPlan` level order |
| MongoDB `Document failed validation` | the collection `SCHEMA` against the document built by `plan` |
| A verify check fails | the detail line shows how many keys differ, with examples; then the reader of each database in [`verify/`](../../src/reldoc/ingestion/verify/) |
| Slow first queries after a load | `finish` was skipped; check the manifest status |

Related: [framework](framework.md), [domains](catalog-credits-ratings.md),
[pipeline](../3-data-flow/pipeline.md), [consistency](../5-databases/consistency.md).
