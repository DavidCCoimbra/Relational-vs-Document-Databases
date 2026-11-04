"""The ratings in MongoDB

What: the `users` and `ratings` collections, their `$jsonSchema` validators and the conversion
of the Parquet tables into documents.
Why: ratings stay in their own collection (not embedded in users or movies), keyed by the
`(user_id, movie_id)` pair, mirroring the MySQL design so both sides answer the same queries.
The one difference is the location: the user's own is in `users`, and each rating keeps a copy,
so the query of the ratings near a point starts from `ratings` with no join to `users`. A user's
location never changes in the workload, so the copies never go stale.

- `UsersCollection`: each user with their rating totals.
- `RatingsCollection`: one document per rating, with its user's location.
- `GeoJsonPoint`: a GeoJSON point and its validator.
"""
