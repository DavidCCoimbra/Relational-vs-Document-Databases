"""Framework: the reusable base of the study. Knows nothing about movies.

What: configuration, logging, errors, connections to the stores, health checks and a generic ETL.
Why: the comparison rules (same limits, same data, same evidence for both databases) are written
once here, so MySQL and MongoDB are always treated the same way. Any domain can build on it.

- `core/`: what every layer needs; depends on nothing else in the project.
- `infrastructure/`: talking to MySQL, MongoDB and Redis; depends only on `core/`.
- `etl/`: extract, check, transform, store in Parquet and load; depends only on `core/`.
"""
