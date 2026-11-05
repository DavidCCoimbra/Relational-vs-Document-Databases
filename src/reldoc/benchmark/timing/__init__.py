"""The time of each query and write, one call at a time.

What: `QueryTimingMeasurement` runs every read (R1 to R10, with the fixed inputs of the plans) and
every write (W1 rates, W2 changes the rating, W3 deletes it, W4 deletes the user) in both
databases, alternating which goes first over the measured runs (an even number), with warmup runs
left out. The reads run in a new order each run, the same for both databases, so no read always
follows the scan of R4; the writes keep their order, since each prepares the next. `TimedSteps`
lists them as `TimedStepDto`s, whose setup is not timed. Each call is a `TimedCallDto`; `summarize`
gives a `TimingSummaryDto` (median and p95) per operation and database, in a
`QueryTimingOutcomeDto`. With `detailed`, each call also keeps the database's CPU and the rows it
returned.
Why: this is the number the assignment asks for, the time of each query in each database, measured
on its own so nothing else in the workload changes it. The writes use a reserved user, so every run
leaves the data as it found it. Its supporting types live in `dtos/`.
"""
