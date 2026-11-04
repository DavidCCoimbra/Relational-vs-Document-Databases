"""The extra measurements, on top of the core benchmark.

What: they reuse the core's reports, clients and schedules, and add what the assignment does not
ask for.
Why: each one answers a question about the method (how big a batch, how long to settle, whether
the machine is quiet), not about MySQL against MongoDB.

- `ingestion/`: load times, sequential against parallel, in balanced blocks (the ETL's own
  manifest already has the time of each load).
- `measurement/`: `TimedLoad`, one load timed the same way for ingestion and the sweep.
- `indexes/`: how long each index group takes to build.
- `thresholds/`: the batch sizes and parse cutoffs the loaders use.
- `concurrency/`: the settle runs, the lost update and the clients in threads.
- `scheduling/`: the order of the ingestion runs and of the batch-size sweep.
- `metrics/`: the live metrics for the Grafana dashboards.
- `preflight/`: the checks before an official run.
"""
