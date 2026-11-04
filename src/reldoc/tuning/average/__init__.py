"""The stored average, an optional schema change.

What: `MySQLStoredAverage` adds a generated column and its index; `MongoStoredAverage` adds a
field, its validator and its index. Both implement `IStoredAverage` (apply or remove).
Why: ranking by average either computes it on every query or reads it stored; this measures
the difference. The names it creates come from `StoredAverageSchema`, which the queries use.

Its supporting types live in `contracts/`.
"""
