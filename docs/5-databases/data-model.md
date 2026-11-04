# Data model

The same data, modelled twice and shown at two levels:
- **logical**: what is stored and how the pieces relate, with no engine types;
- **physical**: the types, validators and indexes each engine really uses.

MySQL keeps the data normalised. MongoDB embeds what a movie page reads together and keeps the
rest in their own collections. The entities behind both models are in
[../1-domain/entities.md](../1-domain/entities.md).

## Logical, relational (MySQL)

Keys only: PK is a primary key, FK a foreign key, UK a unique column.

```mermaid
erDiagram
    collections ||--o{ movies : "groups"
    movies ||--o{ movie_genres : ""
    genres ||--o{ movie_genres : ""
    movies ||--o{ movie_companies : ""
    companies ||--o{ movie_companies : ""
    movies ||--o{ movie_keywords : ""
    keywords ||--o{ movie_keywords : ""
    movies ||--o{ cast_credits : "cast"
    people ||--o{ cast_credits : "plays"
    movies ||--o{ crew_credits : "crew"
    people ||--o{ crew_credits : "works"
    users ||--o{ ratings : "gives, cascade"
    movies ||--o{ ratings : "receives"

    movies {
        int movie_id PK
        int movielens_id UK
        string imdb_id UK
        int collection_id FK
        int rating_count
        decimal rating_sum
    }
    genres {
        int genre_id PK
        string name UK
    }
    movie_genres {
        int movie_id PK,FK
        int genre_id PK,FK
    }
    users {
        int user_id PK
        int rating_count
        decimal rating_sum
        point location
    }
    ratings {
        int user_id PK,FK
        int movie_id PK,FK
        decimal rating
        datetime rated_at
    }
    people {
        int person_id PK
        string name
    }
    cast_credits {
        string credit_id PK
        int movie_id FK
        int person_id FK
        int cast_order
    }
    crew_credits {
        string credit_id PK
        int movie_id FK
        int person_id FK
        string job
    }
```

`collections`, `companies` and `keywords` are dictionaries shaped like `genres` (an id and a
name), and `movie_companies` and `movie_keywords` link tables shaped like `movie_genres`. All
FKs are `RESTRICT` except `ratings.user_id`, which cascades when a user is deleted (W4).

## Logical, documents (MongoDB)

Each box is a collection, one aggregate per document. Solid lines are **embedded**, dotted
lines are **references** by id, and the bold line is a **copy** kept in step with its source.

```mermaid
flowchart LR
    subgraph movies["movies (aggregate)"]
      M["movie<br/>_id, title, dates, money<br/>rating_count, rating_sum"]
      M --- G["genres: list of id, name"]
      M --- CO["companies: list of id, name"]
      M --- K["keywords: list of id, name"]
      M --- CL["collection: id, name"]
      M --- MC["main_cast: top 10<br/>person_id, name, character, order"]
      M --- D["directors: person_id, name"]
    end
    U["users<br/>_id, totals, location"]
    R["ratings<br/>_id: user_id + movie_id<br/>rating, rated_at, location"]
    C["credits<br/>_id = credit_id, type<br/>movie_id, person_id"]
    P["people<br/>_id, name, gender"]
    R -. "movie_id" .-> M
    R -. "user_id" .-> U
    C -. "movie_id" .-> M
    C -. "person_id" .-> P
    U == "location copied" ==> R
    C == "top 10 cast copied" ==> MC
```

## Physical

| | MySQL | MongoDB |
|---|---|---|
| Ids | `INT` (`credit_id` is `CHAR(24)`) | `int`; `ratings._id` is the object `{user_id, movie_id}`; credits use the string `credit_id` |
| Rating | `DECIMAL(2,1)` plus a `CHECK` on half steps from 0.5 to 5 | `double` with `minimum 0.5`, `maximum 5`, `multipleOf 0.5` |
| Totals | `rating_count INT`, `rating_sum DECIMAL(12,1)`, `CHECK rating_count >= 0` | `int` and `double`, `minimum 0` |
| Dates | `DATE` (release), `DATETIME` (rated, UTC) | `date` |
| Money | `BIGINT` | `long`, `minimum 1` |
| Location | `POINT SRID 4326 NOT NULL`, written as long-lat | GeoJSON `{type: "Point", coordinates: [lon, lat]}`, 2 doubles |
| Validation | column types, `NOT NULL`, `CHECK`, FKs | `$jsonSchema`, `validationLevel strict`, `validationAction error`, `additionalProperties false` |
| Embedded lists | (link tables) | `array`; `main_cast` has `maxItems 10` |
| Indexes from the schema | every PK; `UNIQUE` on `movielens_id`, `imdb_id`, `genres.name`; one per FK that does not lead a key | `_id` only |
| Stored average (an improvement) | `average_rating DOUBLE GENERATED ALWAYS AS (rating_sum / rating_count) VIRTUAL`, index `imp_movies_average` | a stored `average_rating` field, kept by the writes, index `imp_movies_genre_average` |

```mermaid
flowchart LR
    subgraph mysql["MySQL physical, users and ratings"]
      MU["users<br/>user_id INT PK<br/>location POINT SRID 4326"]
      MR["ratings<br/>PK user_id, movie_id<br/>rating DECIMAL 2,1 CHECK<br/>rated_at DATETIME"]
      MU -->|"FK, ON DELETE CASCADE"| MR
    end
    subgraph mongo["MongoDB physical, users and ratings"]
      DU["users<br/>_id int<br/>location GeoJSON Point"]
      DR["ratings<br/>_id object user_id, movie_id<br/>rating double, multipleOf 0.5<br/>rated_at date<br/>location GeoJSON Point"]
      DU -.->|"no FK: the writer checks"| DR
    end
```

The tuning indexes come on top of these, by group: see [indexes.md](indexes.md).

Sources:
- MySQL: [CatalogTables.py](../../src/reldoc/catalog/mysql/CatalogTables.py), [RatingsTables.py](../../src/reldoc/ratings/mysql/RatingsTables.py), [CreditsTables.py](../../src/reldoc/credits/mysql/CreditsTables.py), [GeographicPoint.py](../../src/reldoc/ratings/mysql/GeographicPoint.py), [MySQLStoredAverage.py](../../src/reldoc/tuning/average/MySQLStoredAverage.py)
- MongoDB: [MoviesCollection.py](../../src/reldoc/catalog/mongo/MoviesCollection.py), [UsersCollection.py](../../src/reldoc/ratings/mongo/UsersCollection.py), [RatingsCollection.py](../../src/reldoc/ratings/mongo/RatingsCollection.py), [CreditsCollection.py](../../src/reldoc/credits/mongo/CreditsCollection.py), [PeopleCollection.py](../../src/reldoc/credits/mongo/PeopleCollection.py), [GeoJsonPoint.py](../../src/reldoc/ratings/mongo/GeoJsonPoint.py), [MongoStoredAverage.py](../../src/reldoc/tuning/average/MongoStoredAverage.py)

## Each MongoDB choice, and what it costs

| Choice | Why | Cost |
|---|---|---|
| **Embed** genres, companies, keywords, collection | always read with the movie, small and bounded; replaces 3 link tables and their joins (R1–R3, R6) | renaming a genre means updating every movie that has it (never happens in the workload) |
| **Embed** the top 10 cast and the directors | the movie page (R6) is one `find_one` by `_id` | a copy of credits and people; the [verify](consistency.md) checks the exact order |
| **Reference** the full cast and crew in `credits` | hundreds of credits per movie would bloat every movie read | the filmography (R8) needs a `$lookup` to movies |
| One `credits` for cast and crew, told apart by `type` | one place to search a person's work, one index on `person_id` | optional fields per type |
| **Reference** ratings, `_id {user_id, movie_id}` | unbounded per movie and per user; the key matches MySQL's and makes a duplicate impossible | R5 and R9 need a `$lookup` to movies |
| **Copy** the user's location into each rating | R9 starts from `ratings` with a `2dsphere` index and skips the users join | 2 more doubles per rating; W1 reads the user first; the verify counts stale copies |
| Store totals in movies and users | averages (R2, R3, R5) never scan the ratings | every write keeps them in step, in a transaction |

MySQL stores the same totals for the same reason, so the two sides compare like with like.

## Related

- [queries.md](queries.md): how each query uses this model
- [spatial.md](spatial.md): the two point types
- [consistency.md](consistency.md): how the copies and totals stay right
