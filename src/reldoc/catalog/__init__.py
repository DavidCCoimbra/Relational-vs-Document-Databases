"""Catalog domain: movies and what describes them (genres, collections, companies, keywords).

Source: TMDB metadata.

- `etl/`: extractor and transformers for this source.
- `mysql/`: schema (SQLAlchemy Core) and the conversion of the Parquet into rows.
- `mongo/`: `$jsonSchema` validator and the conversion of the Parquet into documents.
"""
