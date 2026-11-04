"""Ingestion: decides which data enters, loads it into both databases, proves it arrived equal.

What: the loaders that write the Parquet set into MySQL and MongoDB, the factory that assembles
the whole ETL, and the two checks that need the data of every domain: the comparison of the two
databases and the sensitivity of the sample to its seed.
Why: it is the first layer that may know all three domains at once, so this is where their
pieces are put in foreign-key order and loaded the same way into both databases.

- `batch/`: what both loaders share.
- `mysql/`, `mongo/`: the loader of each database and the order its tables are written in.
- `pipeline/`: `PipelineFactory`, the full ETL built from the settings.
- `verify/`: the evidence that both databases hold the same data.
- `sample/`: how much a level's sample depends on its seed (the first decision of ingestion).
"""
