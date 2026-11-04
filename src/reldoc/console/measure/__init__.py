"""Console commands that measure. The work is in the benchmark layer: here only the arguments
and the output.

- `BenchConcurrencyCommand` (`bench-concurrency`): concurrent clients against both databases.
- `TimeCommand` (`time`): the time of each query and write, one call at a time.
- `SummaryCommand` (`summary`): the latest results as tables, also saved as Markdown.
- `FiguresCommand` (`figures`): the report's figures from the latest results.
- `BenchIndexesCommand` (`bench-indexes`): each index group, one at a time.
- `BenchImprovementsCommand` (`bench-improvements`): the query and schema improvements.
- `StateBenchCommandBase`: the shared arguments and report of the last two.
- `StorageCommand` (`storage`): how much space data and indexes take.

Its supporting types live in `abstracts/`.
"""
