"""How long loading takes, sequential against parallel.

What: `IngestionTargetDto` is a database, optionally with a MySQL bulk-load shortcut.
`IngestionMeasurement` runs the schedule with `IngestionBenchmark`, which times only `load`
and checks the counts (through `TimedLoad`), keeping an `IngestionSampleDto` per load in the
measurement's report.
`IngestionSummarizer` gives a `ModeSummaryDto` per target and workers, with the speedup over
sequential. The outcome is an `IngestionOutcomeDto`.
Why: a wrong count would look fast, so it stops the measurement; the report is saved even when
a run fails.

Its supporting types live in `dtos/`.
"""
