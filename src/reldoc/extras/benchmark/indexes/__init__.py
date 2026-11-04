"""How long each index group takes to build.

What: `IndexBuildMeasurement` builds each group from nothing, several times, in both databases,
and saves the median (`IndexBuildOutcomeDto`).
Why: building an index is a one-off cost the workload never pays, so it stays apart from the
measurements of the queries.

Its supporting types live in `dtos/`.
"""
