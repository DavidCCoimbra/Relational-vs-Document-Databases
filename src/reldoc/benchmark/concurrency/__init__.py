"""Simulated clients against both databases.

What: `SimulatedClient` is one user with its own reserved id and random generator, mixing reads
and writes; R4 is left out because it aggregates every rating and took most of the databases'
time, so the timing of each query (`time`) measures it on its own. `ClientRunner` creates the
users, runs the clients through `ProcessClientExecution` and returns a `ConcurrencyResultDto`, with
latencies by `LatencyStats`. `ProcessClientExecution` runs one process per client, so neither
the GIL nor one CPU limits the load. `ConcurrencyMeasurement` runs every combination of clients
and `MovieChoice`. `WorkloadDataLoader` reads the ids clients choose from (`WorkloadDataDto`).
Why: the clients keep their own samples and never share a lock, so measuring adds no contention;
failed operations stay in the latencies, because they took that time.

Its supporting types live in `contracts/`, `dtos/`, `enums/`.
"""
