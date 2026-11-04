"""reldoc: a fair benchmark of a relational (MySQL) against a document (MongoDB) database.

What: the same movie data (TMDB + MovieLens), loaded into both databases, under the same
workload, with every run recorded so the results can be reproduced.
Why the layers: each one may only import the ones below it (checked by import-linter).

- `framework/`: the reusable base; knows nothing about movies.
- `catalog/`, `credits/`, `ratings/`: the three domains of the movie data.
- `ingestion/`: samples the data, loads it into both databases and verifies them.
- `bootstrap/`: creates and wires the pieces together.
- `console/`: the `reldoc` command.
"""

__version__ = "0.1.0"
