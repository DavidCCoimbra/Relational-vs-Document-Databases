"""Extras: everything the project measures or checks beyond what the assignment asks.

What: the same folders as the core (`benchmark/`, `console/`), holding only what the
assignment does not require: the parallel-ingestion benchmark, the settle runs, the lost update
and the preflight checks.
Why: the core can be read and debugged alone. An import-linter contract forbids the core from
importing anything here; only the console registers the extra commands.

- `benchmark/`: the extra measurements.
- `console/`: the commands that run them.
"""
