"""Catalog domain: movies and what describes them (genres, collections, companies, keywords).

What: reads the TMDB metadata, turns it into the `movies` table, and says how that table is
stored in each database.
Why: the source is messy (corrupted rows, text-encoded lists, 0 for unknown); everything about
it is handled here, so the databases only ever see clean, typed data.

- `etl/`: extractor and transformers for this source.
- `mysql/`: schema (SQLAlchemy Core) and the conversion of the Parquet into rows.
- `mongo/`: `$jsonSchema` validator and the conversion of the Parquet into documents.
"""
