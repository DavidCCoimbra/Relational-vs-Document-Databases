# The assignment: what is required and what is extra

The project compares MySQL and MongoDB on the same data. The written assignment sets the work in
goals. Besides the data, the ETL and the queries, Goals 2 to 4 ask for ingestion times,
concurrency, query plans, storage and the cost of indexes on writes. **Levels 0 to 2 are the base:
they deliver the written assignment. Only levels 3 to 5 are extra.**

On 4 November 2026 the professor named in person the minimum she will check. It is the table
below; the rest of the written assignment still counts.

## The professor's minimum

| Requirement | Where it lives | How to see it |
|---|---|---|
| A dataset of **100,000 rows** (the ratings) | [`DataLevel.BASE`](../../src/reldoc/framework/core/config/enums/DataLevel.py) sets the target; the clean gate's `RowCountCheck` stops the ETL if the count is wrong ([`PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py)) | `make rebuild` |
| An **ETL that works**, with no timing required | [`PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py) builds it; [`Pipeline`](../../src/reldoc/framework/etl/pipeline/Pipeline.py) runs it | `make rebuild`, see [pipeline](../3-data-flow/pipeline.md) |
| **Timings of the R and W queries** in both databases | [`QueryTimingMeasurement`](../../src/reldoc/benchmark/timing/QueryTimingMeasurement.py): R1–R10 from [`PlannedOperations`](../../src/reldoc/tuning/plans/PlannedOperations.py), W1–W4 from [`TimedSteps`](../../src/reldoc/benchmark/timing/TimedSteps.py) | `make time`, `make time ARGS=--optimized` |
| A **Point data type with a spatial index** | MySQL `POINT SRID 4326` in [`GeographicPoint`](../../src/reldoc/ratings/mysql/GeographicPoint.py); MongoDB GeoJSON in [`GeoJsonPoint`](../../src/reldoc/ratings/mongo/GeoJsonPoint.py); the index is group 5 of [`IndexCatalog`](../../src/reldoc/tuning/indexes/IndexCatalog.py) | `make optimize`, then `make time ARGS=--optimized` (R9) |
| **One large aggregation** (about three joins), adapted by each database | R9, "genres rated near a point": [`MySQLQueries.nearby_genres`](../../src/reldoc/workload/mysql/MySQLQueries.py) and [`MongoPipelines.nearby_genres`](../../src/reldoc/workload/mongo/MongoPipelines.py) | `make answers`, see [queries](../5-databases/queries.md) |
| **Indexes adapted to each database** | [`IndexCatalog`](../../src/reldoc/tuning/indexes/IndexCatalog.py); the kept groups are `KEPT` (1, 2 and 5) | `make optimize`, see [indexes](../5-databases/indexes.md) |
| **Docker**, as it is now | [`compose.yaml`](../../compose.yaml) | `make up` |

The professor also decided two things beyond the list:
- **The CAP-theorem extra is dropped.**
- **The defence is oral and practical.** She reads the code, injects bugs and gives it back for
  us to fix. See the [defence playbook](../7-defence/playbook.md).

## Which goal each part serves

Each requirement on the left, the code that meets it in the middle, the proof on the right.

```mermaid
flowchart LR
    subgraph req["The professor's minimum, 4 November"]
        R1["100,000 rows"]
        R2["ETL that works"]
        R3["R and W query timings"]
        R4["Point type + spatial index"]
        R5["one big aggregation,<br/>about 3 joins, per database"]
        R6["indexes adapted<br/>to each database"]
        R7["practical defence"]
    end
    subgraph code["Code"]
        C1["SampleRatingsTransformer<br/>+ clean gate RowCountCheck"]
        C2["PipelineFactory + Pipeline<br/>loaders, finish"]
        C3["QueryTimingMeasurement<br/>PlannedOperations, TimedSteps"]
        C4["GeographicPoint SRID 4326<br/>GeoJsonPoint, index group 5"]
        C5["R9 nearby_genres<br/>MySQLQueries, MongoPipelines"]
        C6["IndexCatalog<br/>KEPT groups 1, 2, 5"]
        C7["DatabaseVerifier, QueryAnswers,<br/>unit and integration tests"]
    end
    subgraph proof["Proof"]
        P1(["make rebuild<br/>etl manifest: 100000 ratings"]):::exit
        P2(["make verify<br/>13 of 13 checks"]):::exit
        P3(["make time<br/>time report, results tables"]):::exit
        P4(["make plans<br/>the spatial index in the plan"]):::exit
        P5(["make answers<br/>R9 same in both"]):::exit
        P6(["make optimize<br/>before and after times"]):::exit
        P7(["make check, playbook"]):::exit
    end
    R1 --> C1 --> P1
    R2 --> C2 --> P2
    R3 --> C3 --> P3
    R4 --> C4 --> P4
    R5 --> C5 --> P5
    R6 --> C6 --> P6
    R7 --> C7 --> P7
    subgraph written["Rest of the written assignment, Goals 2 to 4: levels 0 to 2"]
        X1["ingestion times, plans, storage,<br/>concurrency, index cost on writes"]
    end
    subgraph extra["Extra: levels 3 to 5, kept apart"]
        X2["src/reldoc/extras: ingest,<br/>settle, lost update, preflight"]
    end
    classDef exit fill:#ffe0b2,stroke:#e65100
```

## What makes a timing valid

A timing only means something if both databases hold the same data and give the same answer.
The professor did not ask for this, but the comparison is not valid without it:
- `make verify` ([`DatabaseVerifier`](../../src/reldoc/ingestion/verify/DatabaseVerifier.py))
  checks that the loaded data is equal;
- `make answers` ([`QueryAnswers`](../../src/reldoc/benchmark/answers/QueryAnswers.py)) checks
  that R1–R10 return equal answers.

[Level 1](../3-data-flow/run-levels.md) runs both.

## Beyond the minimum

Two kinds:

- **The rest of the written assignment, in the core, run by level 2:** ingestion times (the five
  loads), query plans (`make plans`), storage (`make storage`), concurrent clients
  (`make bench-concurrency`), and the cost of each index group and improvement, also on writes
  (`make bench-indexes`, `make bench-improvements`). These are Goal 2 to 4 deliverables, not
  extras.
- **Extra, in [`src/reldoc/extras/`](../../src/reldoc/extras/):** the sequential against parallel
  ingestion benchmark, settling, the lost update and the preflight checks. The core never imports
  them; see [core vs extras](../2-architecture/core-vs-extras.md). Levels 3 to 5 run them.

## The minimum for class

```sh
make level-1
```

This rebuilds both databases, then checks and times them before and after optimizing. It covers
every item of the professor's minimum in a few minutes.
