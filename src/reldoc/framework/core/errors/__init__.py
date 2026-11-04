"""The exception hierarchy.

What: every error the project raises on purpose, all under `ReldocError`.
Why: callers can catch one family (`WorkloadError`, `PipelineError`) without catching bugs or
the drivers' own errors by accident.

- `ReldocError`: the root.
- `WorkloadError`: a workload operation failed and was rolled back. Subclasses:
  `NotFoundError`, `InvalidValueError`, `DuplicateRecordError`, `DuplicateRatingError`.
- `PipelineError`: the ETL failed. Subclass: `QualityGateError`.
- `ServiceUnavailableError`: a store answers but is not ready (e.g. not the Mongo primary).
"""
