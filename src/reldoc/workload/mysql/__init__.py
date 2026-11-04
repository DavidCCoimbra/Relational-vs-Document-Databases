"""The workload in MySQL.

What: `MySQLMovieStore` composes `MySQLMovieReader`, `MySQLMovieWriter` and `MySQLStoreProbe`.
`MySQLQueries` holds every statement of the operations (the probe keeps its own),
`MySQLRowMapper` turns rows into results, `MySQLErrorCode` names the errors the writer reacts
to, and `RetryPolicy` retries them with backoff and jitter, up to 20 attempts. The writer maps
the other errors as MongoDB's writer does: a duplicate key to a duplicate error, a missing parent
(1452) to `NotFoundError`, any other broken constraint to `InvalidValueError`.
Why: reads use their own autocommit engine (a single statement needs no transaction); writes run
in a transaction, retried after a deadlock or lock wait timeout. MongoDB needs no policy of its
own: `with_transaction` retries for up to 120 seconds, with no limit on the attempts, so under
heavy contention a MongoDB write can wait far longer than a MySQL one before it fails.

Its supporting types live in `dtos/`, `enums/`.
"""
