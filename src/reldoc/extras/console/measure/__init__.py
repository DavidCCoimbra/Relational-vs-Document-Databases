"""Console commands for the extra measurements.

- `PreflightCommand` (`preflight`): checks everything that would spoil an official measurement.
- `BenchBatchesCommand` (`bench-batches`): the load time of each batch size, one worker.
- `BenchIngestCommand` (`bench-ingest`): ingestion, sequential and parallel, in blocks.
- `SettleCommand` (`settle`): runs the workload after a load, not counted.
- `LostUpdateCommand` (`lost-update`): demonstrates the lost update in both databases.
"""
