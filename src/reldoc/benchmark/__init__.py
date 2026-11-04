"""Benchmark: the measurements that compare MySQL and MongoDB, and the evidence of each run.

What: every measurement implements `IMeasurement[T]` and returns an outcome DTO with the path of
its report: ingestion, thresholds, concurrency, settle, lost update, index and improvement
states, analytics, storage and catalog writes.
Why: the comparison is only fair if both databases see the same operations, in a balanced
order, on a known machine; each report saves enough to tell later how the numbers came about.

- `measurement/`: the contract every measurement implements, and the latency statistics.
- `reporting/`: reports, the machine and engine state, database CPU.
- `preflight/`: the checks an official run needs before it starts.
- `metrics/`: live metrics for the dashboards, or none.
- `scheduling/`: the balanced, seeded order of the runs.
- `ingestion/`: load times, sequential against parallel.
- `thresholds/`: the batch sizes and parse cutoffs the loaders use.
- `concurrency/`: simulated clients against both databases.
- `states/`: the same cycle before and after each index group or improvement, with the cost
  of adding and removing movies in each.
- `analytics/`: the ratings per year, on its own.
- `storage/`: the space data and indexes take.
"""
