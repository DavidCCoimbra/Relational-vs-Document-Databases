"""Concurrency between clients.

What: `ConflictCounter` counts the retried transactions across threads; `ContentionDto` reports
the server's own counters.
Why: MySQL mostly waits for locks and MongoDB aborts and retries, so each reports what applies
to it, and the benchmark compares them over the same run.

Its supporting types live in `dtos/`.
"""
