"""The ratings in MySQL.

What: the `users` and `ratings` tables and the conversion of the Parquet tables into their rows.
Why: each user keeps a precomputed rating count and sum, so the totals never need a scan of
`ratings`; the `(user_id, movie_id)` key forbids rating a movie twice.

- `RatingsTables`: the two tables, registered in the shared metadata.
- `RatingsRows`: the rows of each table, ready for the batch writer.
- `GeographicPoint`: the `POINT SRID 4326` column type, written and read as (longitude,
  latitude).
"""
