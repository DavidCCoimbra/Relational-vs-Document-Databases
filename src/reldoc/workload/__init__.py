"""Workload: the operations the study measures, the same in both databases.

What: the eight reads (R1 to R8) and the writes (W1 to W4) an application of this data would
run, behind one contract, with one implementation per database.
Why: the benchmark and the tests only know the contract, so the same code runs against MySQL and
MongoDB, and the results, order included, must be identical in both.

- `contracts/`: `IMovieStore` and what tests and measurements need beyond it.
- `model/`: what the operations receive and return.
- `errors/`: what an operation raises when it fails, the same in both databases.
- `mysql/`, `mongo/`: the implementation for each database.
- `composition/`: what both implementations share.
- `concurrency/`: retries and the counters of conflicts between clients.
- `improvements/`: the optional query and schema improvements, off by default.

Its supporting types live in `contracts/`.
"""
