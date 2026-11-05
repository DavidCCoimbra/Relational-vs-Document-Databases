# Indexes

The assignment asks for indexes adapted to each database. They are organised in **groups**:
each group serves one or more queries, and is measured on its own (`make bench-indexes`).

## What exists before any tuning

| | MySQL | MongoDB |
|---|---|---|
| Primary keys | every table | `_id` of every collection (`ratings._id` is `{user_id, movie_id}`) |
| Unique | `movies.movielens_id`, `movies.imdb_id`, `genres.name` | none |
| Foreign keys | InnoDB adds an index for every FK not already leading a key (e.g. `ratings.movie_id`, `cast_credits.person_id`) | there are no FKs, so no indexes come with them |

So MySQL starts ahead: queries that follow a FK (R8) are indexed in MySQL's baseline but not
in MongoDB's. Group 1 exists to close that gap.

## The groups

Defined in [IndexCatalog.py](../../src/reldoc/tuning/indexes/IndexCatalog.py). Every tuning index
starts with `reldoc_`, so the managers never touch the schema's own indexes.

| # | For | MySQL | MongoDB | Kept |
|---|---|---|---|---|
| 1 | FK parity (R8; `movie_id` also serves deleting a movie's credits) | (none; the FKs already did it) | `credits(person_id)`, `credits(movie_id)` | yes |
| 2 | genre and year (R1–R3) | `movies(release_date DESC, movie_id)` | `movies(genres.name, release_date -1, _id)` | yes |
| 3 | user history (R7) | `ratings(user_id, rated_at DESC, movie_id)` | `ratings(_id.user_id, rated_at -1, _id.movie_id)` | no |
| 4 | ratings per year (R4), test only | `ratings(rated_at, rating)` | `ratings(rated_at, rating)` | no |
| 5 | ratings near a point (R9, R10) | `SPATIAL users(location)` | `ratings(location 2dsphere)` | yes |
| 6 | movie page (R6), **MySQL only** | `cast_credits(movie_id, cast_order, person_id)`, `crew_credits(movie_id, job)` | (none: the cast is embedded) | no |

## Which query uses which index

Read left to right: a query (entry) goes through its group to the index each database uses
(exit). Kept groups are bold green; the others stay in the catalog for `bench-indexes`. Groups
1 and 6 are one-sided: each adds to one database what the other already has.

```mermaid
flowchart LR
    R1(["entry: R1 genre + year"]):::entry
    R2(["entry: R2, R3 genre by average"]):::entry
    R4(["entry: R4 ratings per year"]):::entry
    R6(["entry: R6 movie page"]):::entry
    R7(["entry: R7 user history"]):::entry
    R8(["entry: R8 filmography"]):::entry
    R9(["entry: R9 nearby genres"]):::entry
    R10(["entry: R10 nearby director and actor pairs"]):::entry

    G1["group 1, FK parity<br/>MongoDB only"]:::kept
    G2["group 2, genre and year"]:::kept
    G3["group 3, user history"]:::off
    G4["group 4, ratings per year"]:::off
    G5["group 5, near a point"]:::kept
    G6["group 6, movie page<br/>MySQL only"]:::off
    SA["stored average<br/>an improvement, not a group"]:::kept

    R1 --> G2
    R2 --> SA
    R4 --> G4
    R6 --> G6
    R7 --> G3
    R8 --> G1
    R9 --> G5
    R10 --> G5
    R10 -.->|"candidate"| G6

    G1 --> X1(["exit: MongoDB credits person_id<br/>MySQL: its FK index"]):::exit
    G2 --> X2(["exit: MySQL movies release_date DESC, movie_id<br/>MongoDB movies genres.name, release_date, _id"]):::exit
    G3 --> X3(["exit: both: ratings user_id, rated_at DESC, movie_id"]):::exit
    G4 --> X4(["exit: both: ratings rated_at, rating"]):::exit
    G5 --> X5(["exit: MySQL SPATIAL users location<br/>MongoDB 2dsphere ratings location"]):::exit
    G6 --> X6(["exit: MySQL cast_credits movie_id, cast_order, person_id<br/>crew_credits movie_id, job"]):::exit
    SA --> X7(["exit: MySQL imp_movies_average<br/>MongoDB imp_movies_genre_average"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
    classDef kept fill:#c8e6c9,stroke:#1b5e20,stroke-width:3px,font-weight:bold
    classDef off fill:#eeeeee,stroke:#9e9e9e,stroke-dasharray:4 3
```

R5 has no group: it reads one user's ratings through the primary key in both databases. R2
and R3 also filter by genre, which group 2 serves in MongoDB.

**Why these are kept (1, 2, 5)**
- Group 1 is parity: without it, MongoDB scans all credits for R8. In level 1 it took R8 in
  MongoDB from about 60 ms to about 1.7 ms.
- Group 2 matches R1's filter and sort exactly, in each database's own order.
- Group 5 is the spatial index the assignment requires.

**Stable baselines without the spatial index.** Before `optimize`, MySQL plans R9 and R10 from
the statistics `ANALYZE TABLE` samples. With the default 20 pages per index each rebuild got
slightly different statistics and R10 changed plan (R9 too, more rarely), so the baseline moved
from one session to the next. The MySQL service samples 1000 pages (`MYSQL_STATS_PAGES` in
`compose.yaml`): three rebuilds in a row gave the same plans.

**Why the others are not**

These are the reasons in theory. The evidence is `make bench-indexes` (level 2), which measures
each group alone, for reads and for writes only. Confirm them against its results before relying
on them.
- Group 3: R7 reads one user's ratings, which the primary key already reaches by its
  `user_id` prefix, so the index adds write cost for little gain.
- Group 4: R4 reads every rating anyway; a covering index saves little and costs every write.
- Group 6: R6 in MySQL is already under 1 ms at 100k. It stays in the catalog for
  `bench-indexes` to measure.

Details worth knowing:
- `release_date DESC, movie_id` is in the same order as R1's `ORDER BY`. With a mixed order
  (`DESC` then `ASC`), MySQL cannot use an all-ascending index without sorting.
- The stored average adds its own index on each side: `imp_movies_average` in MySQL and
  `imp_movies_genre_average` in MongoDB ([queries.md](queries.md), R2/R3). It comes with the
  improvement, not with a group.
- `FORCE INDEX` (with `STRAIGHT_JOIN`) is used only when the genre is the only filter. There,
  reading the movies best-first and stopping at the limit beats the optimizer's choice; with a
  year or a language the optimizer is left to choose.

## How they are applied

- `make optimize` puts the kept groups in place and turns on the improvements (`ARGS=--off`
  removes them).
- [MySQLIndexManager.py](../../src/reldoc/tuning/indexes/MySQLIndexManager.py) and
  [MongoIndexManager.py](../../src/reldoc/tuning/indexes/MongoIndexManager.py) drop the tuning
  indexes not wanted and create the missing ones.
- MySQL then runs `ANALYZE TABLE`, so the optimizer's statistics see the new indexes.
- After every load, the loaders also run `ANALYZE TABLE` (MySQL) and `planCacheClear`
  (MongoDB), outside the timed part. A baseline measured on stale statistics would make the
  optimized state look better than it is.

## The cost on writes

Every index is updated by every write that touches its collection:
- a rating (W1–W4) updates the `ratings` indexes;
- the totals update the `movies` indexes on the changed fields.

Hence `time` measures W1–W4 before and after, and `bench-indexes --read-share 0` measures a
writes-only workload with each group. In MongoDB, group 5 indexes `ratings` (every rating
write), while MySQL's spatial index is on `users` (only W4 and new users). This is a real
difference of the two designs, not of the engines.

## Related

- [queries.md](queries.md) · [spatial.md](spatial.md)
- [../4-layers/tuning.md](../4-layers/tuning.md)
