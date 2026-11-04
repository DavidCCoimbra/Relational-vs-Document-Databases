"""Simulated clients against both databases.

What: `SimulatedClient` is one user with its own reserved id and random generator, mixing reads
and writes; R4 is left out because it aggregates every rating and took most of the databases'
time, so `AnalyticsMeasurement` measures it on its own. `ClientRunner` creates the users, runs
the clients through an `IClientExecution` and returns a `ConcurrencyResult`, with latencies by
`LatencyStats`. `ProcessClientExecution` runs one process per client, so neither the GIL nor one
CPU limits the load; `ThreadClientExecution` runs them in this process, which the live
dashboards need. `ConcurrencyMeasurement` runs every combination of clients and `MovieChoice`;
`SettleMeasurement` runs the workload, uncounted, after a load: MongoDB is about 10% slower right
after a bulk load and levels off after about 40 minutes. `LostUpdateMeasurement` shows that a
read-add-write without a transaction loses updates in both databases, and the atomic increment
does not. `WorkloadDataLoader` reads the ids clients choose from (`WorkloadData`).
Why: the clients keep their own samples and never share a lock, so measuring adds no contention;
failed operations stay in the latencies, because they took that time.
"""
