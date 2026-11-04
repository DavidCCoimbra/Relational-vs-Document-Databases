"""The contract of a measurement, and how its latencies are summarized.

What: `IMeasurement[T]`, one `run()` returning the measurement's outcome. Each timed call is a
`SampleDto`; `LatencyStats` summarizes them per kind of operation into `OperationSummaryDto`,
with nearest-rank percentiles.
Why: the console runs every measurement the same way and reads a typed result back, and every
measurement computes its percentiles the same way.

Its supporting types live in `contracts/`, `dtos/`.
"""
