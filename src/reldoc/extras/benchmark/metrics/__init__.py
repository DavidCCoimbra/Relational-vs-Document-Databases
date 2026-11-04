"""Live metrics for the Grafana dashboards.

What: `PrometheusRunObserver` exports each run and operation as `reldoc_*` metrics, pushed every
second to the Pushgateway, so a run of seconds still reaches Prometheus after its process ends.
Why: watching a run live helps find a problem; official runs never use it, so measuring adds
no work.
"""
