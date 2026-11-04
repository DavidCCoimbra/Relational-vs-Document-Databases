"""Connections to the stores.

What: `ConnectionBase[T]` is the lifecycle (open once, use, always close, usable with `with`);
each subclass only says how to create and release its client.
Why: MySQL and MongoDB get the same pool size and explicit durability, so neither database is
helped by its connection settings.

- `MySQLConnection`: a SQLAlchemy engine; also holds the shared table `metadata`.
- `MongoConnection`: a client on the replica set, with an explicit write concern.

Its supporting types live in `abstracts/`.
"""
