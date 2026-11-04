"""Concurrency between clients.

What: `RetryPolicy` retries a transaction that lost a conflict, with backoff; `ConflictCounter`
counts the retries across threads; `Contention` reports the server's own counters.
Why: MySQL mostly waits for locks and MongoDB aborts and retries, so each reports what applies
to it, and the benchmark compares them over the same run.
"""
