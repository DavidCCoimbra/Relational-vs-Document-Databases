"""What the operations receive and return.

What: the ids (`UserId`, `MovieId`, `PersonId`, `GenreId` in `Ids`), the `Rating` and `GeoPoint`
value objects, `RatingAverage`, and the commands, queries and results.
Why: the types are the same for both databases, so their results compare field by field. The
ids are distinct types, so a user can never be passed where a movie is expected.

- `commands/`: what the writes receive.
- `queries/`: what a search asks for.
- `results/`: what the reads return.
"""
