# Workload

The operations the study measures: ten reads (R1 to R10) and the writes (W1 to W4) that an
application on this data would run. They sit behind one contract, with one implementation per
database. Everything above this layer (benchmark, tests, answers) only knows the contract.

Code: [`src/reldoc/workload/`](../../src/reldoc/workload/)

## Main pieces

**Contracts** ([`contracts/`](../../src/reldoc/workload/contracts/))
- `IMovieReader`: R1 to R10. Both databases must return the same results, in the same order;
  ties break by id.
- `IMovieWriter`: the writes. Each write is one transaction: the rating and both totals change
  together, or nothing changes.
- `IMovieStore` joins the reader and the writer and adds `close`.
- `IStoreProbe`: what tests and measurements need beyond the workload, such as total
  mismatches, contention counters, a deliberately unsafe write for the lost-update demo,
  `delete_movie`, and `connect`.
- `IProbedStore` joins the store and the probe. Only tests and benchmarks ask for it.

**Model** ([`model/`](../../src/reldoc/workload/model/))
- Ids (`UserId`, `MovieId`, `PersonId`, `GenreId`) are `NewType`s over `int`. The type checker
  stops a user id from going where a movie id is expected.
- Value objects check themselves when created:
  - `Rating` accepts 0.5 to 5.0, in steps of 0.5;
  - `GeoPoint` accepts longitude ±180 and latitude ±90.

  Both raise `InvalidValueError`.
- Commands are what a write receives (`RateMovieCommand`, `AddMovieCommand`).
- Queries are what a read receives (`MovieSearchQuery` with `MovieSort`, `NearbyGenresQuery`).
- Results (`results/`) are DTOs such as `MovieSummaryDto`, `MoviePageDto`, `UserStatsDto` and
  `NearbyGenreDto`. Both databases fill the same ones.

**Errors** ([`errors/`](../../src/reldoc/workload/errors/))
- `WorkloadError` and its subclasses: `NotFoundError`, `InvalidValueError`,
  `DuplicateRecordError` and `DuplicateRatingError`.
- Each writer turns its driver's errors into these, so a caller handles a MySQL failure and a
  MongoDB failure the same way.

**Composition**: `ComposedStoreBase` builds a store from a reader, a writer and a probe and
forwards every call to the right one. `MySQLMovieStore` and `MongoMovieStore` only wire their
three parts.

## MySQL side ([`mysql/`](../../src/reldoc/workload/mysql/))

- `MySQLQueries` holds every SQL statement. The probe keeps its own. Two queries are built from
  their arguments:
  - `search_movies` adds a join or condition per filter;
  - `nearby_genres` (R9) narrows with `ST_Within` and `ST_Buffer`, so the spatial index can be
    used, then keeps only the exact ones with `ST_Distance_Sphere`.
- `MySQLMovieReader` reads through its own autocommit engine, since a single statement needs no
  transaction. `MySQLRowMapper` turns rows into result DTOs.
- `MySQLMovieWriter` runs each write in `engine.begin()`:
  - It updates the totals before the insert. The insert's foreign keys lock the movie and the
    user, and two clients upgrading those locks deadlock.
  - `RetryPolicy` retries deadlocks and lock-wait timeouts, with exponential backoff and jitter,
    up to 20 attempts. Every retry is counted.
  - `MySQLErrorCode` names the codes it reacts to:
    - 1062 (duplicate key) becomes `DuplicateRecordError` or `DuplicateRatingError`;
    - 1452 (missing parent) becomes `NotFoundError`;
    - any other integrity error becomes `InvalidValueError`.
- `MySQLStoreProbe` compares the stored totals with the ratings, in the server.

## MongoDB side ([`mongo/`](../../src/reldoc/workload/mongo/))

- `MongoPipelines` holds every filter and aggregation. Choices worth knowing:
  - The user's ratings are found by a range over the composite `_id`, the only form that uses
    its index.
  - R4 sorts by `rated_at` first, so the ratings-per-year index can cover it.
  - R5 gathers the user's movies into one array and joins them with a single `$lookup`.
  - R9 starts with `$geoWithin` and `$centerSphere` on the location copied into each rating.
- `MongoMovieReader` uses `find` where one is enough and `aggregate` where joins or grouping are
  needed. The movie page (R6) is a single `find_one`, because the movie embeds its genres, main
  cast and directors.
- `MongoMovieWriter` runs each write in `with_transaction`:
  - the read concern is `snapshot` and the write concern is the client's;
  - the driver retries write conflicts; every attempt after the first counts as a conflict;
  - MongoDB has no cascade, so `delete_user` undoes the user's effect on each movie's totals
    and then deletes, in `movie_id` order;
  - 11000 (duplicate key) becomes a duplicate error and 121 (document refused by the validator)
    becomes `InvalidValueError`.
- `MongoDocumentFactory` builds what the writes insert; `MongoDocumentMapper` turns documents
  into results. `documents/` types the shapes, so a wrong field name is caught by the type
  checker.

## How a call flows

```mermaid
flowchart LR
  B[benchmark / tests / answers] -->|IProbedStore| S[ComposedStoreBase]
  S --> R[Reader] & W[Writer] & P[Probe]
  R --> Q1[MySQLQueries / MongoPipelines]
  W --> T[transaction + retries] --> E[same WorkloadError in both]
```

## Improvements ([`improvements/`](../../src/reldoc/workload/improvements/))

They are off by default, so the baseline stays as designed. `StoreImprovementsDto` turns them
on per store.
- **Stored average** (`STORED_AVERAGE`): R2 and R3 sort by a stored `average_rating` instead of
  computing it.
  - MySQL forces its average index only when the genre is the only filter. With a year or a
    language as well, the optimizer chooses.
  - The MongoDB writer keeps the field right with a pipeline update.
  - The field and index names come from `StoredAverageSchema`, shared with
    [tuning](tuning.md).
- **Single-query movie page** (`SINGLE_QUERY_MOVIE_PAGE`): MySQL builds R6 in one statement with
  JSON aggregation, instead of several. MongoDB already reads one document.

## Design choices, and why

- **One contract, two adapters.** Every measurement runs the same code against both databases,
  and [answers](benchmark.md#answers) can prove the results are equal.
- **The order is part of the result.** Every sort ends in an id, so ties never break differently
  in the two databases.
- **The probe is separate.** Unsafe writes and diagnostics never reach normal workload code.
- **Same errors in both.** Retries and error handling in the clients do not depend on the
  database.

More detail: the queries side by side in [queries](../5-databases/queries.md), and transactions
in [consistency](../5-databases/consistency.md).

## When something breaks

| Symptom | Look at |
|---|---|
| `make answers` says one query differs | that query in `MySQLQueries` and in `MongoPipelines`, then the mapper |
| a write leaves totals wrong (`make verify`) | `_adjust_totals` in both writers; `delete_user` in MongoDB |
| a driver error escapes instead of a `WorkloadError` | the `except` blocks in the writer; `MySQLErrorCode` |
| many retries or conflicts under load | `RetryPolicy`; the lock order in `rate_movie` |
| R9 wrong only in one database | the radius (km to radians in MongoDB, metres in MySQL) and the axis order of the point |
