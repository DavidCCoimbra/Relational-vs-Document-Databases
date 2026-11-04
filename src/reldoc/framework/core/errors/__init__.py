"""The exception hierarchy.

What: every error the project raises on purpose, all under `ReldocError`.
Why: callers can catch one family (`PipelineError`, or the workload's errors) without catching
bugs or the drivers' own errors by accident.

- `ReldocError`: the root.
- `PipelineError`: the ETL failed. Subclass: `QualityGateError`.
- `ServiceUnavailableError`: a store answers but is not ready (e.g. not the Mongo primary).
"""
