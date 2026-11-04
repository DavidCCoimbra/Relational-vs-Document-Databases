"""Live metrics of a run, for the Grafana dashboards.

What: `IRunObserver` hears each run and each operation; `NullRunObserver` ignores them. The
observer that exports them to Prometheus is an extra, in `reldoc.extras`.
Why: the dashboards are for watching a run, not for its results: official runs use the null
observer, so measuring adds no work.

Its supporting types live in `contracts/`.
"""
