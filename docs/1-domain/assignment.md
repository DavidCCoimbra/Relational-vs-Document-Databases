# The assignment: what is required and what is extra

The project compares MySQL and MongoDB on the same data. The written assignment sets the theme.
On 4 November 2026 the professor narrowed the scope in person to the list below. Anything not on
it is extra.

## Required

| Requirement | Where it lives | How to see it |
|---|---|---|
| A dataset of **100,000 rows** (the ratings) | [`DataLevel.BASE`](../../src/reldoc/framework/core/config/enums/DataLevel.py) sets the target; the clean gate's `RowCountCheck` stops the ETL if the count is wrong ([`PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py)) | `make rebuild` |
| An **ETL that works**, with no timing required | [`PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py) builds it; [`Pipeline`](../../src/reldoc/framework/etl/pipeline/Pipeline.py) runs it | `make rebuild`, see [pipeline](../3-data-flow/pipeline.md) |
| **Timings of the R and W queries** in both databases | [`QueryTimingMeasurement`](../../src/reldoc/benchmark/timing/QueryTimingMeasurement.py): R1–R9 from [`PlannedOperations`](../../src/reldoc/tuning/plans/PlannedOperations.py), W1–W4 from [`TimedSteps`](../../src/reldoc/benchmark/timing/TimedSteps.py) | `make time`, `make time ARGS=--optimized` |
| A **Point data type with a spatial index** | MySQL `POINT SRID 4326` in [`GeographicPoint`](../../src/reldoc/ratings/mysql/GeographicPoint.py); MongoDB GeoJSON in [`GeoJsonPoint`](../../src/reldoc/ratings/mongo/GeoJsonPoint.py); the index is group 5 of [`IndexCatalog`](../../src/reldoc/tuning/indexes/IndexCatalog.py) | `make optimize`, then `make time ARGS=--optimized` (R9) |
| **One large aggregation** (about three joins), adapted by each database | R9, "genres rated near a point": [`MySQLQueries.nearby_genres`](../../src/reldoc/workload/mysql/MySQLQueries.py) and [`MongoPipelines.nearby_genres`](../../src/reldoc/workload/mongo/MongoPipelines.py) | `make answers`, see [queries](../5-databases/queries.md) |
| **Indexes adapted to each database** | [`IndexCatalog`](../../src/reldoc/tuning/indexes/IndexCatalog.py); the kept groups are `KEPT` (1, 2 and 5) | `make optimize`, see [indexes](../5-databases/indexes.md) |
| **Docker**, as it is now | [`compose.yaml`](../../compose.yaml) | `make up` |

The professor also decided two things beyond the list:
- **The CAP-theorem extra is dropped.**
- **The defence is oral and practical.** She reads the code, injects bugs and gives it back for
  us to fix. See the [defence playbook](../7-defence/playbook.md).

## What makes a timing valid

A timing only means something if both databases hold the same data and give the same answer.
The professor did not ask for this, but the comparison is not valid without it:
- `make verify` ([`DatabaseVerifier`](../../src/reldoc/ingestion/verify/DatabaseVerifier.py))
  checks that the loaded data is equal;
- `make answers` ([`QueryAnswers`](../../src/reldoc/benchmark/answers/QueryAnswers.py)) checks
  that R1–R9 return equal answers.

[Level 1](../3-data-flow/run-levels.md) runs both.

## Extra

Everything else is extra. Two kinds:

- **Inside the core, run by level 2:** query plans (`make plans`), storage (`make storage`),
  concurrent clients (`make bench-concurrency`), and the cost of each index group and
  improvement (`make bench-indexes`, `make bench-improvements`).
- **In [`src/reldoc/extras/`](../../src/reldoc/extras/):** the batch-size sweep, ingestion
  benchmarks, settling, the lost update, the preflight checks, live monitoring, the sample check
  and the Redis cache. The core never imports them; see
  [core vs extras](../2-architecture/core-vs-extras.md). Levels 3 to 6 run them.

## The minimum for class

```sh
make level-1
```

This rebuilds both databases, then checks and times them before and after optimizing. It covers
every required item in a few minutes.
