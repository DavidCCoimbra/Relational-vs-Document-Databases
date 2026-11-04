# reldoc documentation

reldoc compares MySQL and MongoDB on the same data: TMDB movies, MovieLens ratings and GeoNames
cities. It loads the data into both databases, proves that both hold the same content and answer
every query the same way, then measures each query and write.

The [project README](../README.md) shows how to install and run. These pages explain what the
project does and why it is built this way. Read the folders in order; each page covers one topic
and is short.

## Reading order

| Folder | Read it to learn | Pages |
|---|---|---|
| [1-domain](1-domain/) | the problem before the code: what was asked, the data, the rules | [assignment](1-domain/assignment.md), [datasets](1-domain/datasets.md), [entities](1-domain/entities.md) |
| [2-architecture](2-architecture/) | how the code is organised and which rules keep it that way | [overview](2-architecture/overview.md), [conventions](2-architecture/conventions.md), [import rules](2-architecture/import-rules.md), [core vs extras](2-architecture/core-vs-extras.md) |
| [3-data-flow](3-data-flow/) | the path from the raw files to the results | [pipeline](3-data-flow/pipeline.md), [run levels](3-data-flow/run-levels.md), [reports](3-data-flow/reports.md) |
| [4-layers](4-layers/) | one package at a time, in the same order as `src/reldoc/` | [framework](4-layers/framework.md), [catalog, credits, ratings](4-layers/catalog-credits-ratings.md), [ingestion](4-layers/ingestion.md), [workload](4-layers/workload.md), [tuning](4-layers/tuning.md), [benchmark](4-layers/benchmark.md), [console and bootstrap](4-layers/console-and-bootstrap.md) |
| [5-databases](5-databases/) | the comparison itself: models, queries, indexes | [data model](5-databases/data-model.md), [queries](5-databases/queries.md), [indexes](5-databases/indexes.md), [spatial](5-databases/spatial.md), [consistency](5-databases/consistency.md) |
| [6-results](6-results/) | what the numbers say | [level 1](6-results/level-1.md) |
| [7-defence](7-defence/) | where to look when something breaks | [playbook](7-defence/playbook.md) |

## Short paths

- **For the class:** [assignment](1-domain/assignment.md), [queries](5-databases/queries.md),
  [spatial](5-databases/spatial.md), [level 1](6-results/level-1.md).
- **For the practical defence:** [playbook](7-defence/playbook.md), then the layer page of the
  code that broke.
- **To change the code:** [overview](2-architecture/overview.md),
  [conventions](2-architecture/conventions.md), [import rules](2-architecture/import-rules.md).

## How these pages are written

- Each page explains one topic and stays under about 150 lines.
- They link to the code instead of copying it, and explain the reasons the code alone does not
  show.
- Every number names the session that produced it, so it can be checked and repeated.
- A change to the code updates its page in the same commit.
