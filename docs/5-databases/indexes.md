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
| 1 | FK parity (R8, R6 credits) | (none; the FKs already did it) | `credits(person_id)`, `credits(movie_id)` | yes |
| 2 | genre and year (R1–R3) | `movies(release_date DESC, movie_id)` | `movies(genres.name, release_date -1, _id)` | yes |
| 3 | user history (R7) | `ratings(user_id, rated_at DESC, movie_id)` | `ratings(_id.user_id, rated_at -1, _id.movie_id)` | no |
| 4 | ratings per year (R4), test only | `ratings(rated_at, rating)` | `ratings(rated_at, rating)` | no |
| 5 | ratings near a point (R9) | `SPATIAL users(location)` | `ratings(location 2dsphere)` | yes |
| 6 | movie page (R6), **MySQL only** | `cast_credits(movie_id, cast_order, person_id)`, `crew_credits(movie_id, job)` | (none: the cast is embedded) | no |

**Why these are kept (1, 2, 5)**
- Group 1 is parity: without it, MongoDB scans all credits for R8. In level 1 it took R8 in
  MongoDB from about 60 ms to about 1.7 ms.
- Group 2 matches R1's filter and sort exactly, in each database's own order.
- Group 5 is the spatial index the assignment requires.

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
