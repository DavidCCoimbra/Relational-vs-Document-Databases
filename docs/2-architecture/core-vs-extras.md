# Core vs extras

The project measures more than the assignment asks. To keep what is required easy to read
(and to debug in the practical defence), everything else lives apart, in
[`src/reldoc/extras/`](../../src/reldoc/extras/).

## What is core

What the assignment and the professor require (see [assignment](../1-domain/assignment.md)):

- the ETL that loads the same 100,000 ratings into both databases, and the verify that proves it;
- the reads and writes of the workload and their **timings** in each database;
- a `Point` type with a spatial index, and one large aggregation with three joins (R9);
- indexes adapted to each database; the comparison before and after.

The core also keeps a few measurements the report uses (concurrency, index and improvement
states, storage), because they explain the timings.

## What is extra

Everything the professor does not require: the batch-size sweep, the parallel-ingestion
benchmark, the index build times, settling after a load, the lost-update demo, the preflight
checks of the machine, the live Prometheus dashboards, the statistical check of the sample, the
thread-based clients, and the Redis cache.

## The mirror

`extras/` repeats the core's folder layout, so an extra sits at the same path it would have in
the core:

| Extra | Path | Core counterpart |
|---|---|---|
| batch-size sweep | `extras/benchmark/thresholds/` | `benchmark/` |
| ingestion benchmark and its schedule | `extras/benchmark/ingestion/`, `extras/benchmark/scheduling/` | `benchmark/scheduling/` |
| one timed load | `extras/benchmark/measurement/` | `benchmark/measurement/` |
| settle, lost update, thread clients | `extras/benchmark/concurrency/` | `benchmark/concurrency/` |
| preflight checks | `extras/benchmark/preflight/` | `benchmark/` |
| Prometheus observer | `extras/benchmark/metrics/` | `benchmark/metrics/` |
| index build times | `extras/benchmark/indexes/`, `extras/tuning/indexes/` | `tuning/indexes/` |
| sample check | `extras/ingestion/sample/` | `ingestion/` |
| Redis settings, connection, health | `extras/framework/...` | `framework/...` |
| their commands | `extras/console/data/`, `extras/console/measure/` | `console/` |

**Why a mirror:** moving an extra into the core (or back) is a move, not a redesign, and the
reader already knows where to look.

## The one rule

**The core never imports the extras.** An import-linter contract enforces it
([import rules](import-rules.md), contract 4). Extras import the core freely.

Only the `console` may reach into `extras/`:
- it registers the extra commands in `COMMANDS`
  ([`console/__init__.py`](../../src/reldoc/console/__init__.py));
- `doctor` also checks Redis, and `bench-concurrency` can run its clients as threads and export
  metrics to Prometheus, using extra classes.

Delete `extras/` and those console lines, and the core still builds, tests and runs.

## How extras plug in outside Python

- **Scripts.** [`scripts/run.sh`](../../scripts/run.sh) runs levels 1 and 2 (core). Levels 3 to
  6 come from [`scripts/extras/levels.sh`](../../scripts/extras/levels.sh), with the Linux-only
  helpers (CPU pinning, chosen batch sizes) in `scripts/extras/lib/`. See
  [run levels](../3-data-flow/run-levels.md).
- **Compose profiles.** In [`compose.yaml`](../../compose.yaml) only `mysql` and `mongo` start
  by default. Redis is in the `extras` profile (`make up-redis`); Prometheus, Grafana and the
  exporters are in `observability` (`make up-obs`, or `MONITORING=1` on a level). The `bench`
  service, where `reldoc` runs, is in `tools`.
- **Make.** Extra targets have their own section, *Extras: beyond the assignment*, in `make help`.
