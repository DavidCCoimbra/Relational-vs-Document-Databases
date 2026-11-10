# reldoc documentation

reldoc compares MySQL and MongoDB on the same data: TMDB movies, MovieLens ratings and world
cities. It loads the data into both databases, proves that both hold the same content and answer
every query the same way, then measures each query and write.

The [project README](../README.md) shows how to install and run. These pages explain what the
project does and why it is built this way. Read the folders in order; each page covers one topic
and is short.

The [interactive explainer](explainer/index.html) covers the same ground with steppers, toggles
and charts. Open it in a browser; it needs no network. After a new run, refresh its numbers with
`python3 scripts/explainer_data.py`, and its code atlas after a class is added or moved with
`python3 scripts/explainer_atlas.py`.

## Big picture

```mermaid
flowchart LR
    IN(["entry: data/raw<br/>TMDB, MovieLens, world cities"]):::entry
    subgraph etl["ETL: make rebuild"]
        EX["extract"] --> G1["raw gate"] --> TR["transform<br/>sample 100k, locate users,<br/>embed cast"] --> G2["clean gate"] --> PQ["Parquet"]
    end
    subgraph dbs["Load, then finish"]
        MY[("MySQL")]
        MO[("MongoDB")]
    end
    IN --> EX
    PQ --> MY & MO
    MY & MO --> VER["verify<br/>same data"]
    MY & MO --> WL["workload<br/>R1–R10 reads, W1–W4 writes"]
    WL --> ANS["answers<br/>same results"]
    WL --> MEAS["measurements<br/>time, plans, storage, concurrency,<br/>index and improvement states"]
    OPT["optimize<br/>kept indexes, stored average"] -.->|"after state"| MY & MO
    VER & ANS & MEAS --> MAN[("data/manifests<br/>one JSON per step")]
    MAN --> SUM["summary"]
    SUM --> OUT(["exit: data/results<br/>session.md, answers"]):::exit
    OUT -.-> DEF["defence playbook"]
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

The rounded shapes are where a flow starts (entry, green) and what it leaves behind (exit,
orange); every flow diagram in these pages uses the same convention. A time only counts when
`verify` and `answers` both pass: the same data and the same results in both databases.

## Reading order

| Folder | Read it to learn | Pages |
|---|---|---|
| [0-start](0-start/) | every `make` command, what it does and its flags; debugging tools | [make commands](0-start/make-commands.md), [debugging](0-start/debugging.md) |
| [1-domain](1-domain/) | the problem before the code: what was asked, the data, the rules | [assignment](1-domain/assignment.md), [datasets](1-domain/datasets.md), [entities](1-domain/entities.md) |
| [2-architecture](2-architecture/) | how the code is organised and which rules keep it that way | [overview](2-architecture/overview.md), [code flow](2-architecture/code-flow.md), [deployment](2-architecture/deployment.md), [conventions](2-architecture/conventions.md), [import rules](2-architecture/import-rules.md), [core vs extras](2-architecture/core-vs-extras.md) |
| [3-data-flow](3-data-flow/) | the path from the raw files to the results | [pipeline](3-data-flow/pipeline.md), [run levels](3-data-flow/run-levels.md), [reports](3-data-flow/reports.md) |
| [4-layers](4-layers/) | one package at a time, in the same order as `src/reldoc/` | [framework](4-layers/framework.md), [catalog, credits, ratings](4-layers/catalog-credits-ratings.md), [ingestion](4-layers/ingestion.md), [workload](4-layers/workload.md), [tuning](4-layers/tuning.md), [benchmark](4-layers/benchmark.md), [console and bootstrap](4-layers/console-and-bootstrap.md) |
| [5-databases](5-databases/) | the comparison itself: models, queries, indexes | [data model](5-databases/data-model.md), [queries](5-databases/queries.md), [indexes](5-databases/indexes.md), [spatial](5-databases/spatial.md), [consistency](5-databases/consistency.md) |
| [6-results](6-results/) | what the numbers say: the Linux campaign, levels 1 to 5 | [overview](6-results/README.md), [level 1](6-results/level-1.md), [level 2](6-results/level-2.md), [level 3](6-results/level-3.md), [level 4](6-results/level-4.md), [level 5](6-results/level-5.md) |
| [7-defence](7-defence/) | where to look when something breaks | [playbook](7-defence/playbook.md) |

## Short paths

- **Start here:** [make commands](0-start/make-commands.md), then the big picture above.
- **For the class:** [assignment](1-domain/assignment.md), [queries](5-databases/queries.md),
  [spatial](5-databases/spatial.md), [results](6-results/README.md).
- **For the practical defence:** [playbook](7-defence/playbook.md), then the layer page of the
  code that broke.
- **To change the code:** [overview](2-architecture/overview.md), [code flow](2-architecture/code-flow.md),
  [conventions](2-architecture/conventions.md), [import rules](2-architecture/import-rules.md).

## How these pages are written

- Each page explains one topic and stays under about 150 lines.
- They link to the code instead of copying it, and explain the reasons the code alone does not
  show.
- Every number names the session that produced it, so it can be checked and repeated.
- A change to the code updates its page in the same commit.
