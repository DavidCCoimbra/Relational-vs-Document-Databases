"""Quality checks and gates between the pipeline stages.

What: checks that look at one table, and gates that run a list of checks.
Why: invalid data stops before it reaches the Parquet set or either database. The checks are
generic; each domain declares its own when assembling the gates.

- `QualityCheckBase`: one check on one table; subclasses say what to evaluate.
- `SchemaCheck`, `NotEmptyCheck`, `RowCountCheck`, `UniqueKeyCheck`, `NotNullCheck`,
  `ReferentialIntegrityCheck`: the available checks.
- `QualityGate`: runs its checks; `enforce` stops the pipeline when an ERROR check fails.
- `GateReport`, `CheckResultDto`: what a gate found, recorded in the manifest.
- `Severity`: ERROR stops the pipeline, WARNING is only recorded.
"""
