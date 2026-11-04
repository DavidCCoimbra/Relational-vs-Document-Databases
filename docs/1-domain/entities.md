# Entities and their rules

The code is split into three domains, one per source:
- **catalog**: movies and what describes them;
- **ratings**: users and their ratings;
- **credits**: people, cast and crew.

The table names below are MySQL's. MongoDB groups the same data into five collections; see the
[data model](../5-databases/data-model.md).

```mermaid
erDiagram
    MOVIE ||--o{ RATING : "is rated in"
    USER ||--o{ RATING : gives
    MOVIE ||--o{ CAST_CREDIT : has
    MOVIE ||--o{ CREW_CREDIT : has
    PERSON ||--o{ CAST_CREDIT : "acts in"
    PERSON ||--o{ CREW_CREDIT : "works on"
    MOVIE }o--o{ GENRE : "has (movie_genres)"
    MOVIE }o--o{ KEYWORD : "has (movie_keywords)"
    MOVIE }o--o{ COMPANY : "made by (movie_companies)"
    MOVIE }o--o| COLLECTION : "belongs to"
```

## Movie (catalog)

- **Identity:** the TMDB id (`movie_id`). The `movielens_id` and `imdb_id` are kept and unique.
- **Totals:** `rating_count` and `rating_sum`, stored on the movie. Every rating write updates
  them in the same transaction. They are stored, not computed per query, so listing movies by
  average needs no join. `make verify` checks they match the ratings.
- **Average:** derived as sum / count, or none when there are no ratings
  ([`RatingAverage`](../../src/reldoc/workload/model/RatingAverage.py)).
- **Clean values:** TMDB's 0 for an unknown runtime, budget or revenue becomes empty.
  [`BuildMoviesTransformer`](../../src/reldoc/catalog/etl/BuildMoviesTransformer.py) owns these
  cleaning decisions.
- **Lists:** genres, keywords, companies and the collection are dictionaries. A genre name is
  unique.
- Source: [`CatalogTables`](../../src/reldoc/catalog/mysql/CatalogTables.py).

## User and rating (ratings)

- **User:** the MovieLens user id, plus the same stored totals as a movie, plus a **location**.
- **Location:** a [`GeoPoint`](../../src/reldoc/workload/model/GeoPoint.py) (longitude, latitude),
  with longitude within ±180 and latitude within ±90. It is generated near a big GeoNames city;
  see [datasets](datasets.md).
- **Rating:** one per user and movie (the primary key is the pair), with a value and the time it
  was given (`rated_at`, UTC).
- **Rating value:** a [`Rating`](../../src/reldoc/workload/model/Rating.py) from 0.5 to 5 in steps
  of 0.5. The rule is enforced in three places:
  - the value object, in the code;
  - a `CHECK` constraint in MySQL ([`RatingsTables`](../../src/reldoc/ratings/mysql/RatingsTables.py));
  - `minimum`, `maximum` and `multipleOf` in MongoDB's validator
    ([`RatingsCollection`](../../src/reldoc/ratings/mongo/RatingsCollection.py)).
- **Deleting a user** deletes their ratings and takes them off the movie totals.

## Person and credit (credits)

- **Person:** TMDB id, name and gender. A person who appears with different names keeps the one
  used most often ([`credits/etl`](../../src/reldoc/credits/etl/__init__.py)).
- **Cast credit:** person, movie, character and billing order.
- **Crew credit:** person, movie, department and job.
- Each credit keeps its TMDB `credit_id`. One person can hold several credits in the same movie.

## The rules of [`CreditRules`](../../src/reldoc/credits/CreditRules.py)

The ETL, the queries and the verification all read these two rules from that file:

- **Main cast = the first 10** (`MAIN_CAST_SIZE`), ordered by billing order, then person id,
  then character. The movie page (R6) shows them. MongoDB embeds exactly these in each movie
  document ([`EmbedCreditsSubsetTransformer`](../../src/reldoc/credits/etl/EmbedCreditsSubsetTransformer.py)).
- **Director = a crew credit whose job is `"Director"`** (`DIRECTOR_JOB`). Every director is
  embedded in the movie, not only the first.

`make verify` checks that the embedded cast is exactly the first 10, in that order, and that the
directors match.

## Identifiers

[`Ids`](../../src/reldoc/workload/model/Ids.py) types `UserId`, `MovieId`, `PersonId` and
`GenreId` as distinct types, so the type checker catches a movie id passed where a user id is
expected.
