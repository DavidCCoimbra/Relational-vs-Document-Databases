# Queries: R1–R10 and W1–W4

Both databases answer the same calls from one contract, `IMovieStore`. `make answers` proves
the reads return the same results ([consistency.md](consistency.md)). The fixed inputs come from
[PlannedOperations.py](../../src/reldoc/tuning/plans/PlannedOperations.py): genre `Drama`,
year 1995, limit 20, top 5 genres, 100 km for R9, and the busiest user, movie and person.

Where the code lives:

| | MySQL | MongoDB |
|---|---|---|
| Reads | [MySQLMovieReader.py](../../src/reldoc/workload/mysql/MySQLMovieReader.py) | [MongoMovieReader.py](../../src/reldoc/workload/mongo/MongoMovieReader.py) |
| Query text | [MySQLQueries.py](../../src/reldoc/workload/mysql/MySQLQueries.py) | [MongoPipelines.py](../../src/reldoc/workload/mongo/MongoPipelines.py) |
| Writes | [MySQLMovieWriter.py](../../src/reldoc/workload/mysql/MySQLMovieWriter.py) | [MongoMovieWriter.py](../../src/reldoc/workload/mongo/MongoMovieWriter.py) |

"Optimized" means after `make optimize`: the kept index groups plus two improvements, the
stored average and the one-query movie page ([indexes.md](indexes.md)).

## Reads

**R1: movies of a genre in a year, newest first.**
- MySQL: `movies` joined to `movie_genres` and `genres`, a `release_date` range, then
  `ORDER BY release_date DESC, movie_id LIMIT`.
- MongoDB: `find` on `genres.name` plus a `release_date` range, sorted, limited. No join: the
  genres are embedded.
- Index: group 2. MySQL uses `release_date DESC, movie_id`; MongoDB uses
  `genres.name, release_date -1, _id`.

**R2: movies of a genre by average rating.** **R3: the same, with at least 20 ratings.**
- Baseline: both compute `rating_sum / rating_count` per movie and sort, MySQL in SQL and
  MongoDB in a `$project`/`$sort` pipeline.
- Optimized, MySQL: the average is a `VIRTUAL` generated column with the index
  `imp_movies_average (average DESC, movie_id)`. When the genre is the only filter, the query
  forces that index (`STRAIGHT_JOIN` + `FORCE INDEX`), so it reads the best movies first and
  stops at the limit. With a year or a language too, the optimizer chooses.
- Optimized, MongoDB: a stored `average_rating` field, kept by the writes, with the index
  `genres.name, average_rating -1, _id`. A plain `find` + `sort`.

**R4: ratings per year (count and sum).** A full aggregation, test only.
- MySQL: `GROUP BY YEAR(rated_at)`.
- MongoDB: `$sort` on `rated_at`, then `$project` to `rated_at` and `rating`, then `$group`
  by year. Sorting first is what lets the group 4 index `(rated_at, rating)` cover the scan.
  Without that index it costs an in-memory sort.
- Index: group 4, which is not kept, so R4 is the same before and after.

**R5: a user's totals and favourite genres.**
- MySQL: the totals from `users`, then `ratings` → `movie_genres` → `genres`,
  `GROUP BY` genre, top 5. It walks the ratings key by its `user_id` prefix.
- MongoDB: the totals from `users`. Then the user's ratings (a range on the composite `_id`)
  are pushed into **one array of movie ids**, and a single `$lookup` fetches all those movies
  at once, followed by `$unwind` and `$group` by genre. One join instead of one per rating took
  R5 from about 36 ms to about 7 ms.

**R6: the movie page (title, genres, top 10 cast, directors).**
- MySQL baseline: 4 queries (movie, genres, main cast, directors).
- MySQL optimized: 1 query with `JSON_ARRAYAGG` subqueries.
- MongoDB: one `find_one` by `_id`. Everything is embedded.
- Index: the primary keys. Group 6 (MySQL only) can help the cast lookup.

**R7: a user's last 20 ratings, with titles.**
- MySQL: `ratings` by `user_id`, ordered by `rated_at DESC`, joined to `movies`.
- MongoDB: the `_id` range plus `_id.user_id`, `$sort`, `$limit 20`, and only then a
  `$lookup` for the 20 titles.
- Index: group 3 `(user_id, rated_at DESC, movie_id)`, not kept.

**R8: a person's filmography.**
- MySQL: `UNION ALL` of `cast_credits` and `crew_credits` by `person_id`, joined to
  `movies`. The FK index on `person_id` already exists.
- MongoDB: `credits` by `person_id`, then a `$lookup` to movies.
- Index: group 1 (`credits.person_id`) gives MongoDB the index MySQL got from its FK.

**R9: genres rated near a point. The professor's big aggregation: 3 joins and a spatial
filter.**
- MySQL: `users` → `ratings` → `movie_genres` → `genres`. `ST_Within` against a slightly wider
  `ST_Buffer` lets the spatial index drop far users, then `ST_Distance_Sphere` decides. It
  `GROUP BY` genre with count, sum and distinct users, `HAVING` at least 5, ordered by average.
- MongoDB: `$geoWithin` / `$centerSphere` on the location copied into `ratings` (no users
  join), one `$lookup` per rating to read the movie's genres, `$unwind` twice, `$group` with
  `$addToSet` for users, `$match`, `$sort`.
- Index: group 5, `SPATIAL` on `users.location` and `2dsphere` on `ratings.location`.
- Details in [spatial.md](spatial.md).

**R10: director and lead actor pairs, by genre, best rated near a point. The same question as
R9, much deeper: where the two data models differ most.**
- MySQL: **7 joins**. `users` → `ratings` → `movie_genres` → `genres`, `crew_credits` (job
  Director) → `people`, `cast_credits` (`cast_order = 0`) → `people`. The same spatial filter as
  R9, `GROUP BY` director, actor and genre, `HAVING` at least 3, top 20 by average.
- MongoDB: **1 `$lookup`**. `$geoWithin` on the ratings, one `$lookup` to the movie, then
  everything else is already inside it: `$unwind` the embedded `main_cast` (keeping order 0),
  `directors` and `genres`, `$group`, `$sort`, `$limit`.
- Same answers: the verify proves the embedded directors are all of them and the embedded cast
  is exactly the first ten, so both count the same pairs; `make answers` checks the result.
- First reading, 100k, optimized, 6 runs (not an official measurement): MySQL about 200 ms,
  MongoDB about 100 ms. The first heavy read where MongoDB wins, because the joins MySQL does at
  read time were done once, at load time, when the movie document was built.
- Index: group 5 (spatial). Group 6 (`cast_credits(movie_id, cast_order, …)`,
  `crew_credits(movie_id, job)`) is a candidate to speed MySQL up; measure it before keeping it.

## Writes

Every write is one transaction that also keeps the stored totals of the movie and the user in
step. `time` runs them on a reserved user, so the data ends as it began.

| | What | MySQL | MongoDB |
|---|---|---|---|
| **W1** | rate a movie | update the movie and user totals **first**, then `INSERT` the rating (this lock order avoids a deadlock between clients rating the same movie) | read the user's location, insert the rating with its copy, `$inc` the totals |
| **W2** | change a rating | `SELECT … FOR UPDATE` the old value, `UPDATE`, adjust the totals by the difference | `find_one_and_update` returns the old value, then the totals |
| **W3** | delete a rating | lock, `DELETE`, subtract from the totals | `find_one_and_delete`, then the totals |
| **W4** | delete a user | one `UPDATE … JOIN` subtracts every rating from its movie, then `DELETE` the user (the FK cascade removes the ratings) | no cascade: read the user's ratings sorted by movie, `bulk_write` the movie totals, `delete_many` the ratings, delete the user |

With the stored average on, MongoDB's movie update becomes a pipeline update that also
recomputes `average_rating`. MySQL's generated column needs no change to the writes.

## Related

- [data-model.md](data-model.md) · [indexes.md](indexes.md) · [consistency.md](consistency.md)
- [../6-results/level-1.md](../6-results/level-1.md): the times
