"""How one load is timed, for the extra ingestion measurements.

What: `TimedLoad` plans first, pauses, times only `load` and then checks the counts, returning a
`TimedLoadDto` for the ingestion benchmark.
Why: a wrong count would look fast, so it stops the measurement.

Its supporting types live in `dtos/`.
"""
