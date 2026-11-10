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

The core also holds the rest of the written assignment (Goals 2 to 4): ingestion times, query
plans, storage, concurrency and the cost of each index group on writes. Levels 0 to 2 run it.

## What is extra

Everything beyond the written assignment, run by levels 3 to 5: the parallel-ingestion
benchmark, settling after a load, the lost-update demo and the preflight checks of the machine.

## The mirror

`extras/` repeats the core's folder layout, so an extra sits at the same path it would have in
the core:

| Extra | Path | Core counterpart |
|---|---|---|
| ingestion benchmark and its schedule | `extras/benchmark/ingestion/`, `extras/benchmark/scheduling/` | `benchmark/scheduling/` |
| one timed load | `extras/benchmark/measurement/` | `benchmark/measurement/` |
| settle, lost update | `extras/benchmark/concurrency/` | `benchmark/concurrency/` |
| preflight checks | `extras/benchmark/preflight/` | `benchmark/` |
| their commands | `extras/console/measure/` | `console/` |

**Why a mirror:** moving an extra into the core (or back) is a move, not a redesign, and the
reader already knows where to look.

## The one rule

**The core never imports the extras.** An import-linter contract enforces it
([import rules](import-rules.md), contract 4). Extras import the core freely.

Only the `console` may reach into `extras/`: it registers the extra commands in `COMMANDS`
([`console/__init__.py`](../../src/reldoc/console/__init__.py)).

Delete `extras/` and those console lines, and the core still builds, tests and runs.

## How extras plug in outside Python

- **Scripts.** [`scripts/run.sh`](../../scripts/run.sh) runs levels 0 to 2 (core). Levels 3 to
  5 come from [`scripts/extras/levels.sh`](../../scripts/extras/levels.sh), with the Linux-only
  helpers (Docker checks, CPU pinning) in `scripts/extras/lib/`. See
  [run levels](../3-data-flow/run-levels.md).
- **Compose profiles.** In [`compose.yaml`](../../compose.yaml) only `mysql` and `mongo` start
  by default. The `bench` service, where `reldoc` runs, is in `tools`.
- **Make.** Extra targets live in [`make/extras.mk`](../../make/extras.mk), with their own
  section, *Extras: beyond the assignment*, in `make help-all`.
