"""The extra measurements, on top of the core benchmark.

What: they reuse the core's reports, clients and schedules, and add what the assignment does not
ask for.
Why: each one answers a question about the method (how much parallel loads gain, how long to
settle, whether the machine is quiet), not about MySQL against MongoDB.

- `ingestion/`: load times, sequential against parallel, in balanced blocks (the ETL's own
  manifest already has the time of each load).
- `batches/`: the load time of each batch size, and the best one for each database.
- `measurement/`: `TimedLoad`, one load timed with its counts checked.
- `concurrency/`: the settle runs and the lost update.
- `scheduling/`: the order of the ingestion runs.
- `preflight/`: the checks before an official run.
"""
