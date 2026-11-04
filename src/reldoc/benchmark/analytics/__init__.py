"""The ratings per year, measured on its own.

What: `AnalyticsMeasurement` repeats the call with one client, alternating databases, keeps an
`AnalyticsCallDto` per call and an `AnalyticsSummaryDto` per database in an `AnalyticsOutcomeDto`.
Why: a full aggregation grows with the data; in the mixed workload it hid every other operation.
"""
