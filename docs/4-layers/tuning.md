# Tuning

What can make each database faster, and the evidence of what it changed. There are three parts:
- the candidate indexes, in groups;
- the stored average, an optional schema change;
- the execution plans of R1 to R9, captured from the queries the stores really send.

Code: [`src/reldoc/tuning/`](../../src/reldoc/tuning/)

## Main pieces

**Index groups**: [`indexes/IndexCatalog.py`](../../src/reldoc/tuning/indexes/IndexCatalog.py)

Each group pairs the MySQL indexes and the MongoDB indexes that serve the same queries. Each
database gets the index that suits its own query, so a group can be one-sided.

| # | Group | MySQL | MongoDB | Kept |
|---|---|---|---|---|
| 1 | foreign-key parity (R8) | none, the foreign keys already index | `credits.person_id`, `credits.movie_id` | yes |
| 2 | genre and year (R1–R3) | `movies(release_date DESC, movie_id)` | `movies(genres.name, release_date -1, _id)` | yes |
| 3 | user history (R7) | `ratings(user_id, rated_at DESC, movie_id)` | `ratings(_id.user_id, rated_at -1, _id.movie_id)` | no |
| 4 | ratings per year (R4, test only) | `ratings(rated_at, rating)` | `ratings(rated_at, rating)` | no |
| 5 | ratings near a point (R9) | `SPATIAL users(location)` | `ratings(location 2dsphere)` | yes |
| 6 | movie page (R6, MySQL only) | `cast_credits(movie_id, cast_order, person_id)`, `crew_credits(movie_id, job)` | none: the cast is embedded | no |

- `KEPT` (groups 1, 2 and 5) is the final design that `optimize` applies.
- The other groups exist to be measured with `bench-indexes`.

**Index managers**: `MySQLIndexManager` and `MongoIndexManager` implement `IIndexManager`.
- `set_groups(numbers)` leaves exactly those groups in place: it drops the others and creates
  the missing ones. It returns how long that took.
- Both only touch indexes whose name starts with `IndexCatalog.PREFIX` (`reldoc_`). Indexes from
  the schema (primary keys, foreign keys, the `_id`) are never touched.
- `refresh_statistics()`: MySQL runs `ANALYZE TABLE` on every table. MongoDB has nothing to
  refresh, because `dbStats` is always current.
- `size_bytes()` and `data_bytes()` feed the [storage](benchmark.md#storage-reporting-summary-figures)
  measurement.

**Stored average** ([`average/`](../../src/reldoc/tuning/average/)): two implementations of
`IStoredAverage` (`apply`, `remove`).
- **MySQL**: a `VIRTUAL` generated column, `rating_sum / NULLIF(rating_count, 0)`, plus the index
  `(average DESC, movie_id)`. MySQL keeps it right with no change to the writes.
- **MongoDB**: a real field, set for every movie. It also widens the validator and adds the
  index `(genres.name, average -1, _id)`. The writer keeps the field right only when the store
  has the stored-average improvement on (see [workload](workload.md#improvements-improvements)).
- `remove` puts the schema back as it was: it drops the index and the field, and in MongoDB it
  restores the validator.

**Plans** ([`plans/`](../../src/reldoc/tuning/plans/))
- `PlannedOperations` runs R1 to R9 with fixed arguments: genre Drama, year 1995, at least 20
  ratings, limit 20, the top 5 genres, 100 km and at least 5 ratings for R9. `time`, `plans` and
  `answers` all use it, so they measure the same calls.
- `PlanInputsFinder.busiest` picks the inputs from the clean Parquet: the user with the most
  ratings, the most rated movie, the person with the most credits, and that user's location as
  the centre of R9. A plan should show a real cost, not an empty result.
- `MySQLPlanCapture` listens to the read engine (`before_cursor_execute`), then runs
  `EXPLAIN ANALYZE` on each statement it saw.
- `MongoPlanCapture` uses `MongoCommandListener` to catch each command, then runs `explain` with
  `executionStats`. `MongoExplainSummary` keeps the figures that matter.

## How it flows

```mermaid
flowchart LR
  O[make optimize] --> SG[set_groups KEPT] --> A[stored average apply] --> AN[refresh statistics]
  P[make plans] --> F[PlanInputsFinder] --> PO[PlannedOperations on the store] --> C[capture + explain] --> J[plans report]
```

- [`OptimizeCommand`](../../src/reldoc/console/tuning/OptimizeCommand.py) calls
  `Workbench.set_optimized`. It prints the index sizes and names in each database. `--off`
  removes everything.
- [`IndexesCommand`](../../src/reldoc/console/tuning/IndexesCommand.py) leaves any chosen groups
  (`--groups 2 5`).
- [`PlansCommand`](../../src/reldoc/console/tuning/PlansCommand.py) saves `plans-<label>`.
  `--optimized` explains the improved queries.

## Design choices, and why

- **Groups, not single indexes.** A group is what a query needs in each database, so it is
  measured as one change. Its write cost shows up in the
  [states benchmark](benchmark.md#concurrency-and-states).
- **Only what the prefix marks is touched.** Moving between states can never drop an index the
  schema relies on.
- **Plans come from the real store.** A plan can never describe a different query from the one
  being timed.
- **Statistics after every change.** After a load or an index change, MySQL plans on stale
  statistics until `ANALYZE` runs. Before this was fixed, it made the baseline look much slower
  than it is. Today the loader, `optimize` and `indexes` all refresh the statistics.

More detail: why each group exists in [indexes](../5-databases/indexes.md), and the R9 index in
[spatial](../5-databases/spatial.md).

## When something breaks

| Symptom | Look at |
|---|---|
| `optimize` leaves an index you did not expect | `IndexCatalog.KEPT`; `_existing()` in the manager (prefix filter) |
| a query does not use its index | `make plans`; then whether statistics were refreshed |
| R2 or R3 wrong only after optimizing | the stored-average field (MongoDB writer) or the column (MySQL); `make answers ARGS=--optimized` |
| `optimize --off` fails halfway | `remove` in `MySQLStoredAverage` or `MongoStoredAverage`; both skip what is already gone |
