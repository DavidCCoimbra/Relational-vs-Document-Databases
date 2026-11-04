"""Ratings domain: user ratings, the main component of each dataset level.

What: reads the MovieLens ratings, draws the sample of the level, translates the ids to TMDB,
places each user near a GeoNames city, and says how users and ratings are stored in each
database.
Why: the level is defined by its number of ratings, so this domain decides which users (and
therefore which movies) are in scope. The catalog and credits domains build on its output.

- `etl/`: extractor, linking, sampling and totals.
- `mysql/`: schema and the conversion of the Parquet into rows.
- `mongo/`: `$jsonSchema` validators and the conversion of the Parquet into documents.
"""
