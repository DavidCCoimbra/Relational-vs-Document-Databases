"""Extras: everything the project measures or checks beyond what the assignment asks.

What: the same folders as the core (`benchmark/`, `ingestion/`, `console/`), holding only what
neither the assignment nor the professor requires: the batch-size sweep, the settle runs, the
lost update, the preflight checks, the live dashboards, the statistical check of the sample,
the ingestion benchmark and the Redis cache.
Why: the core can be read and debugged alone. An import-linter contract forbids the core from
importing anything here; only the console registers the extra commands.

- `benchmark/`: the extra measurements.
- `ingestion/`: the check of the sample against the population.
- `tuning/`: the time each index group takes to build.
- `framework/`: the Redis cache's settings, connection and health check.
- `console/`: the commands that run them.
"""
