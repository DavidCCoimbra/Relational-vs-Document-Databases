"""Extras: everything the project measures or checks beyond what the assignment asks.

What: the same folders as the core (`benchmark/`, `tuning/`, `console/`), holding only what
neither the assignment nor the professor requires: the batch-size sweep, the settle runs, the
lost update, the preflight checks, the index build times and the ingestion benchmark.
Why: the core can be read and debugged alone. An import-linter contract forbids the core from
importing anything here; only the console registers the extra commands.

- `benchmark/`: the extra measurements.
- `tuning/`: the time each index group takes to build.
- `console/`: the commands that run them.
"""
