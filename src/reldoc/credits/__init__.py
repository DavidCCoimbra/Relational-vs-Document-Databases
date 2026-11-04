"""Credits domain: people and their participation in the movies (cast and crew).

What: reads the TMDB credits of the in-scope movies, builds people, cast and crew, embeds a
subset in each movie, and says how they are stored in each database.
Why: credits are the largest and most nested source (one text blob per movie), so parsing
them is the most expensive step of the ETL and the one that runs in parallel.

- `Gender`: how TMDB codes a person's gender.
- `etl/`: extractor, parser and transformers for this source.
- `mysql/`: schema and the conversion of the Parquet into rows.
- `mongo/`: `$jsonSchema` validators and the conversion of the Parquet into documents.
"""
