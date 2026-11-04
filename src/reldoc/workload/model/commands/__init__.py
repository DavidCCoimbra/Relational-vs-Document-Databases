"""What the writes receive.

- `RateMovieCommand`: a new rating (W1), stored in UTC with whole seconds.
- `AddMovieCommand`: a new movie with its genres and cast (W4), as `GenreDto` and `CastCreditDto`.

Its supporting types live in `dtos/`.
"""
