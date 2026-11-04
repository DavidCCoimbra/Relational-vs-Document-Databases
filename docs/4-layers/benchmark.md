# Benchmark

The measurements that compare MySQL and MongoDB, and the evidence each one leaves behind. Each
measurement implements `IMeasurement[T]`, runs both databases under the same conditions, and
saves a JSON report that says how its numbers came about.

Code: [`src/reldoc/benchmark/`](../../src/reldoc/benchmark/). The measurements beyond the
assignment live in `reldoc.extras` (see [core vs extras](../2-architecture/core-vs-extras.md)).

## Main pieces

| Package | What it measures or does |
|---|---|
| [`timing/`](../../src/reldoc/benchmark/timing/) | the time of each query and write, one call at a time (**the assignment's number**) |
| [`answers/`](../../src/reldoc/benchmark/answers/) | proves both databases return the same results |
| [`concurrency/`](../../src/reldoc/benchmark/concurrency/) | simulated clients reading and writing at once |
| [`states/`](../../src/reldoc/benchmark/states/) | the same client cycle before and after each index group or improvement |
| [`storage/`](../../src/reldoc/benchmark/storage/) | the space data and indexes take |
| [`reporting/`](../../src/reldoc/benchmark/reporting/) | the report file, the machine and engine state, database CPU |
| [`summary/`](../../src/reldoc/benchmark/summary/), [`figures/`](../../src/reldoc/benchmark/figures/) | the results as Markdown tables and charts |
| [`scheduling/`](../../src/reldoc/benchmark/scheduling/), [`measurement/`](../../src/reldoc/benchmark/measurement/), [`metrics/`](../../src/reldoc/benchmark/metrics/) | balanced order, latency statistics, live-metrics hook |

## Timing

`QueryTimingMeasurement` (`make time`) runs R1 to R9 and W1 to W4 in both databases, one call
at a time. By default it makes 3 warmup runs and 30 measured runs.
- **Same calls.** The reads come from `PlannedOperations` with the `PlanInputsFinder` inputs (see
  [tuning](tuning.md#main-pieces)). `TimedSteps` lists them.
- **Order.**
  - Which database goes first alternates over the *measured* runs, so the number of measured
    runs must be even. The warmup does not upset the balance.
  - Within a run, the reads are shuffled with the run's seed, the same order in both databases,
    so no read always follows the heavy R4.
  - The writes keep their order, because each one prepares the next.
- **Writes on a reserved user.**
  - W1 rates a movie (the setup, untimed, creates the user);
  - W2 changes the rating;
  - W3 deletes it;
  - W4 deletes the user (its setup rates again).

  Leftovers from an interrupted run are deleted first, so every run leaves the data as it found
  it.
- **Result.** The median and p95 per operation and database (`TimingSummaryDto`). With
  `--detailed`, each call also keeps the database CPU and the number of rows returned.
  `--optimized` uses the improvements; run `make optimize` first.

## Answers

`QueryAnswers` (`make answers`) runs R1 to R9 once in each database, with the same inputs as
`time`, and compares the two results.
- `PlainValue` turns a result into plain JSON values:
  - dates become text;
  - floats are rounded to 6 decimals, so two databases dividing a little differently still
    agree.
- An `AnswerDto` holds both values and says whether they are the `same`. The order counts.
- `AnswersMarkdown` writes `data/results/<session>-answers.md`. The answer appears once when
  both agree; when they differ, MySQL and MongoDB appear side by side.
- The command fails if any answer differs, so a level stops. A time is only worth comparing when
  both databases gave the same answer.

## Concurrency and states

- `SimulatedClient` is one user with its own reserved id and seeded random generator.
  - It mixes reads and writes, 80% reads by default.
  - The reads are R1, R2, R3, R5, R6, R7 and R8. R4 is left out because it aggregates every
    rating and would dominate the mix; `time` measures it on its own.
- `ClientRunner` deletes leftover reserved users, creates fresh ones, runs the clients and
  always deletes them at the end.
  - Latencies are summarized by `LatencyStats`, with nearest-rank percentiles.
  - Failed operations stay in the latencies, because they took that time.
- `ProcessClientExecution` runs one OS process per client, so neither the GIL nor one CPU caps
  the load.
- `ConcurrencyMeasurement` runs every combination of client count and `MovieChoice`, in blocks
  ordered by `BalancedOrder`.
- `StateMeasurement` repeats that cycle for each state:
  - `IndexStateChange` adds index groups;
  - `ImprovementStateChange` adds the improvements on top of the kept groups;
  - after each state, `CatalogWritesMeasurement` adds and removes reserved movies, since the
    client mix never writes movies;
  - the databases are restored at the end.

## Storage, reporting, summary, figures

- `StorageMeasurement` refreshes the statistics first, then saves data and index sizes. MySQL
  only reports current sizes after `ANALYZE`.
- `MeasurementReport` writes `data/manifests/<time>_<kind>-<level>.json`. The file holds:
  - a header: seeds, code version, `monitoring`, the **session**, parameters, the environment,
    and the engine state before and after;
  - the status, which is saved even when the run fails.
- `ReportShelf` reads only the reports of one session: the newest by default, or another with
  `--session`. Within that, it takes the latest report of each kind, so a summary never mixes
  runs.
- `ResultsSummary` (`make summary`) writes these sections:
  - Ingestion;
  - Equivalence (verify);
  - Same answers;
  - Time of each query and write, before and after;
  - Storage;
  - Concurrent clients;
  - the index and improvement states, for both the reads-and-writes mix and the writes-only mix.

  An answer within 10% is shown as "about the same". A report measured with monitoring on is
  marked as not official.
- `ResultsFigures` (`make figures`) draws query times, loads, storage and concurrency as PDF
  and PNG from the same reports. No number is ever typed by hand.

```mermaid
flowchart LR
  M[measurement] --> R[MeasurementReport JSON, tagged with session] --> S[ReportShelf by session]
  S --> MD[ResultsSummary .md] & FG[ResultsFigures pdf/png]
```

## Design choices, and why

- **Balanced, seeded order.** Machine drift and cache warmth hit both databases alike, and a run
  can be repeated exactly.
- **Reserved ids for writes.** Measuring never changes the data other measurements read.
- **Every report is self-describing.** A number without its machine, code version and engine
  state cannot be checked. See [reports](../3-data-flow/reports.md).
- **The live metrics are an extra.** Official runs use `NullRunObserver`, so watching costs
  nothing.

## When something breaks

| Symptom | Look at |
|---|---|
| `time` refuses to start ("must be even") | `--runs` is odd; `BalancedOrder.require_even` |
| a reserved user or movie left behind | `_forget` in timing; the cleanup in `ClientRunner.run`; rerun the command |
| the summary mixes old and new numbers | the `session` field in the reports; `ReportShelf`; `--session` |
| `answers` reports DIFFERENT | the section in `<session>-answers.md`, then [workload](workload.md#when-something-breaks) |
| a figure or section is missing | that report kind is missing in the session, or its `status` is `failed` |
