"""The results in one place, readable.

What: `ResultsSummary` reads the latest report of each kind through a `ReportShelf` (the load
times, the equivalence checks, the time of each query and write before and after optimizing,
storage, concurrency and the index and improvement states) and writes them as Markdown tables
with `MarkdownTable`: each database side by side, before and after, and how much faster.
`ReportReadings` turns each report into the numbers the summary uses. `SessionTimes` reads the
level's `progress.log`: how long each step took, and the whole run.
Why: every measurement saves a complete JSON report, made for checking and repeating, not for
reading; the summary is what goes into the class and the report.
"""
