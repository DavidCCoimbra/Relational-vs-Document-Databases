"""Console commands for the extra measurements.

- `PreflightCommand` (`preflight`): checks everything that would spoil an official measurement.
- `BenchIngestCommand` (`bench-ingest`): ingestion, sequential and parallel, in blocks.
- `IndexBuildsCommand` (`bench-index-builds`): how long each index group takes to build.
- `BenchThresholdsCommand` (`bench-thresholds`): sweeps batch sizes and cut-offs.
- `SettleCommand` (`settle`): runs the workload after a load, not counted.
- `LostUpdateCommand` (`lost-update`): demonstrates the lost update in both databases.
"""
