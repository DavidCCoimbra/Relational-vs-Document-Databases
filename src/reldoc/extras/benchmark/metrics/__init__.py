"""Live metrics for the Grafana dashboards.

What: `PrometheusRunObserver` exports each run and operation as `reldoc_*` metrics.
Why: watching a run live helps find a problem; official runs never use it, so measuring adds
no work.
"""
