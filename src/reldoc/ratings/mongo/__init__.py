"""The ratings in MongoDB

What: the `users` and `ratings` collections, their `$jsonSchema` validators and the conversion
of the Parquet tables into documents.
Why: ratings stay in their own collection (not embedded in users or movies), keyed by the
`(user_id, movie_id)` pair, mirroring the MySQL design so both sides answer the same queries.

- `UsersCollection`: each user with their rating totals.
- `RatingsCollection`: one document per rating.
"""
