"""Console commands that measure. The work is in the benchmark layer: here only the arguments
and the output.

- `PreflightCommand` (`preflight`): checks everything that would spoil an official measurement.
- `BenchIngestCommand` (`bench-ingest`): ingestion, sequential and parallel.
- `BenchThresholdsCommand` (`bench-thresholds`): sweeps batch sizes and cut-offs.
- `BenchConcurrencyCommand` (`bench-concurrency`): concurrent clients against both databases.
- `BenchAnalyticsCommand` (`bench-analytics`): the analytical queries alone.
- `BenchIndexesCommand` (`bench-indexes`): each index group, one at a time.
- `BenchImprovementsCommand` (`bench-improvements`): the query and schema improvements.
- `StateBenchCommandBase`: the shared arguments and report of the last two.
- `SettleCommand` (`settle`): runs the workload after a load, not counted.
- `LostUpdateCommand` (`lost-update`): demonstrates the lost update in both databases.
- `StorageCommand` (`storage`): how much space data and indexes take.
"""
