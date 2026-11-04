"""What each database server says about itself.

What: `MySQLServerState` and `MongoServerState` read the server's host name, its durability
settings, its cache and the counters that show background work (fsyncs, checkpoints).
Why: a measurement saves the state of both servers around each run; the SQL and the
`serverStatus` fields belong with the connections, not in the code that measures.
"""
