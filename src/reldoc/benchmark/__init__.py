"""Benchmark: the measurements that compare MySQL and MongoDB, and the evidence of each run.

What: every measurement implements `IMeasurement[T]` and returns an outcome DTO with the path of
its report: the time of each query, whether both databases answer the same, concurrency, index
and improvement states, storage and catalog writes.
The time of each load is in the ETL's own manifest; the measurements beyond the assignment
live in `reldoc.extras`.
Why: the comparison is only fair if both databases see the same operations, in a balanced
order, on a known machine; each report saves enough to tell later how the numbers came about.

- `measurement/`: the contract every measurement implements, and the latency statistics.
- `reporting/`: reports, the machine and engine state, database CPU.
- `metrics/`: what a run reports as it goes; the core only ignores it.
- `scheduling/`: the balanced, seeded order of the runs.
- `concurrency/`: simulated clients against both databases.
- `states/`: the same cycle before and after each index group or improvement, with the cost
  of adding and removing movies in each.
- `timing/`: the time of each query and write, one call at a time.
- `answers/`: the result of each query in both databases, compared.
- `storage/`: the space data and indexes take.
- `summary/`: the latest results as readable tables.
- `figures/`: the report's figures, drawn from the same reports.
"""
