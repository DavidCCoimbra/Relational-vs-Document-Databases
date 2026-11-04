"""Live metrics of a run, for the Grafana dashboards.

What: `IRunObserver` hears each run and each operation. `PrometheusRunObserver` exports them as
`reldoc_*` metrics; `NullRunObserver` ignores them.
Why: the dashboards are for watching a run, not for its results: official runs use the null
observer, so measuring adds no work.
"""
