# Data model

The same data, modelled twice. MySQL keeps it normalised. MongoDB embeds what a movie page reads
together, and keeps the rest in its own collections.

## MySQL: normalised tables

```mermaid
erDiagram
    collections ||--o{ movies : "collection_id"
    movies ||--o{ movie_genres : ""
    genres ||--o{ movie_genres : ""
    movies ||--o{ movie_companies : ""
    companies ||--o{ movie_companies : ""
    movies ||--o{ movie_keywords : ""
    keywords ||--o{ movie_keywords : ""
    movies ||--o{ cast_credits : ""
    people ||--o{ cast_credits : ""
    movies ||--o{ crew_credits : ""
    people ||--o{ crew_credits : ""
    users ||--o{ ratings : "ON DELETE CASCADE"
    movies ||--o{ ratings : ""
```

| Table | Key | Notes |
|---|---|---|
| `movies` | `movie_id` | `movielens_id` and `imdb_id` unique; `rating_count` and `rating_sum` (stored totals) |
| `genres`, `companies`, `keywords`, `collections` | own id | dictionaries; `genres.name` is `UNIQUE` |
| `movie_genres`, `movie_companies`, `movie_keywords` | `(movie_id, x_id)` | link tables, both columns are FKs |
| `users` | `user_id` | totals plus `location POINT SRID 4326 NOT NULL` |
| `ratings` | `(user_id, movie_id)` | `rating` checked to half steps 0.5–5; `rated_at`; FK to users cascades |
| `people` | `person_id` | name, gender |
| `cast_credits`, `crew_credits` | `credit_id` (TMDB's 24 chars) | FKs to movie and person |

All FKs are `RESTRICT` except `ratings.user_id`, which cascades when a user is deleted (W4).
InnoDB creates an index for every FK that is not the leading column of an existing key. That
matters for [indexes](indexes.md): MySQL starts with more indexes than MongoDB.

Sources:
- [CatalogTables.py](../../src/reldoc/catalog/mysql/CatalogTables.py)
- [RatingsTables.py](../../src/reldoc/ratings/mysql/RatingsTables.py)
- [CreditsTables.py](../../src/reldoc/credits/mysql/CreditsTables.py)
- [GeographicPoint.py](../../src/reldoc/ratings/mysql/GeographicPoint.py)

## MongoDB: five collections

```mermaid
flowchart LR
    subgraph movies
      M["_id, title, dates, money...<br/>rating_count, rating_sum<br/>collection {id, name}<br/>genres [ {id, name} ]<br/>companies [ ]  keywords [ ]<br/>main_cast [ top 10 ]<br/>directors [ ]"]
    end
    subgraph users
      U["_id, rating_count, rating_sum<br/>location: GeoJSON Point"]
    end
    subgraph ratings
      R["_id {user_id, movie_id}<br/>rating, rated_at<br/>location (copy of the user's)"]
    end
    subgraph credits
      C["_id = credit_id<br/>movie_id, person_id, type<br/>character, order | department, job"]
    end
    subgraph people
      P["_id, name, gender?"]
    end
    R -. movie_id .-> M
    R -. user_id .-> U
    C -. movie_id .-> M
    C -. person_id .-> P
```

Every collection has a strict `$jsonSchema` validator (`validationLevel: strict`,
`validationAction: error`, `additionalProperties: false`). Types, ranges and the half-step
rating are checked by the database, as MySQL's column types and `CHECK`s do. Missing values
are left out of the document, never stored as `null`.

Sources:
- [MoviesCollection.py](../../src/reldoc/catalog/mongo/MoviesCollection.py)
- [UsersCollection.py](../../src/reldoc/ratings/mongo/UsersCollection.py)
- [RatingsCollection.py](../../src/reldoc/ratings/mongo/RatingsCollection.py)
- [CreditsCollection.py](../../src/reldoc/credits/mongo/CreditsCollection.py)
- [PeopleCollection.py](../../src/reldoc/credits/mongo/PeopleCollection.py)
- [GeoJsonPoint.py](../../src/reldoc/ratings/mongo/GeoJsonPoint.py)

## Each MongoDB choice, and what it costs

| Choice | Why | Cost |
|---|---|---|
| **Embed** genres, companies, keywords and collection as `{id, name}` | always read with the movie, small, bounded; replaces 3 link tables and their joins (R1–R3, R6) | renaming a genre means updating every movie that has it (never happens in the workload) |
| **Embed** the top 10 of the cast (`main_cast`, `maxItems: 10`) and the directors | the movie page (R6) becomes one `find_one` by `_id` | a copy of credits and people; the [verify](consistency.md) checks the exact order against `credits` |
| **Reference** the full cast and crew in `credits` | a movie has hundreds of credits; embedding them all would bloat every movie read | the filmography (R8) needs a `$lookup` to movies |
| One `credits` collection for cast and crew, told apart by `type` | one place to search a person's work, one index on `person_id` | optional fields per type (`character`/`order` vs `department`/`job`) |
| **Reference** ratings in their own collection, `_id {user_id, movie_id}` | 100 000 ratings, unbounded per movie and per user; the key is the same as MySQL's and makes a duplicate impossible | queries that need movie data per rating (R5, R9) pay a `$lookup` |
| **Copy** the user's location into each rating | R9 starts from `ratings` with a `2dsphere` index and skips the join to `users` | every rating stores 2 extra doubles; W1 reads the user's location first. A user's location never changes in the workload, so the copies never go stale; the verify counts stale copies anyway |
| Store `rating_count` and `rating_sum` in movies and users | the averages (R2, R3, R5) never scan the ratings | every write keeps them in step, in a transaction (see [consistency](consistency.md)) |

MySQL stores the same totals for the same reason, so the two sides compare like with like.

## Related

- [queries.md](queries.md): how each query uses this model
- [spatial.md](spatial.md): the two point types
- [../1-domain/entities.md](../1-domain/entities.md): the rules behind the fields
