"""The figures of the report, drawn from the reports.

What: `ResultsFigures` reads the latest reports (through the `ReportShelf` and `ReportReadings`
of the summary) and draws the time of each query and write before and after optimizing, the
load times, the space of data and indexes, and the throughput of concurrent clients, each as
PDF (for the LaTeX report) and PNG.
Why: the figures come from the same reports as the numbers in the text, never typed by hand, so
a new run redraws them all.
"""
