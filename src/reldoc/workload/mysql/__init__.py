"""The workload in MySQL.

What: `MySQLMovieStore` composes `MySQLMovieReader`, `MySQLMovieWriter` and `MySQLStoreProbe`.
`MySQLQueries` holds every statement, `MySQLRowMapper` turns rows into results, and
`MySQLErrorCode` names the errors the writer reacts to.
Why: reads use their own autocommit engine (a single statement needs no transaction); writes run
in a transaction, retried after a deadlock or lock wait timeout.
"""
