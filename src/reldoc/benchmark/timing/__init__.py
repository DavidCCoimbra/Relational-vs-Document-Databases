"""The time of each query and write, one call at a time.

What: `QueryTimingMeasurement` runs every read (R1 to R9, with the fixed inputs of the plans)
and every write (W1 rates, W2 changes the rating, W3 deletes it, W4 deletes the user) in both
databases, alternating which goes first, with warmup runs left out. `TimedSteps` lists them as
`TimedStepDto`s, whose setup is not timed. Each call is a `TimedCallDto`; `summarize` gives a
`TimingSummaryDto` (median and p95) per operation and database, in a `QueryTimingOutcomeDto`.
With `detailed`, each call also keeps the database's CPU and the rows it returned.
Why: this is the number the assignment asks for, the time of each query in each database,
measured on its own so nothing else in the workload changes it. The writes use a reserved
user, so every run leaves the data as it found it.

Its supporting types live in `dtos/`.
"""
