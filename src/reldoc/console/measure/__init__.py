"""Console commands that measure. The work is in the benchmark layer: here only the arguments
and the output.

- `BenchConcurrencyCommand` (`bench-concurrency`): concurrent clients against both databases.
- `BenchAnalyticsCommand` (`bench-analytics`): the analytical queries alone.
- `BenchIndexesCommand` (`bench-indexes`): each index group, one at a time.
- `BenchImprovementsCommand` (`bench-improvements`): the query and schema improvements.
- `StateBenchCommandBase`: the shared arguments and report of the last two.
- `StorageCommand` (`storage`): how much space data and indexes take.
"""
