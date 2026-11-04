# Consistency and equivalence

Two questions:
- Does each database stay correct while it is written?
- Do the two hold the same data and give the same answers?

## Transactions

| | MySQL | MongoDB |
|---|---|---|
| Unit | `engine.begin()`: one transaction per write, commit or rollback | `with_transaction` on a session, on the replica set |
| Isolation | InnoDB default (`REPEATABLE READ`); the old value is read with `SELECT … FOR UPDATE` | read concern `snapshot` |
| Durability | `innodb_flush_log_at_trx_commit=1`, binary log on (defaults in `compose.yaml`) | write concern `w: majority`, `journal: true` (`durable_writes`) |
| On a conflict | [RetryPolicy.py](../../src/reldoc/workload/mysql/RetryPolicy.py) retries deadlocks (1213) and lock wait timeouts (1205): up to 20 attempts, exponential backoff with jitter | the driver retries on a transient write conflict |
| Conflicts counted | every retry | every attempt after the first |
| Reads | their own `AUTOCOMMIT` engine: a single statement needs no transaction | no session |

Counting conflicts the same way lets the concurrency benchmark compare contention between the
two. Sources:
[MySQLMovieWriter.py](../../src/reldoc/workload/mysql/MySQLMovieWriter.py),
[MongoMovieWriter.py](../../src/reldoc/workload/mongo/MongoMovieWriter.py),
[MySQLMovieStore.py](../../src/reldoc/workload/mysql/MySQLMovieStore.py).

## Stored totals

`movies` and `users` keep `rating_count` and `rating_sum`, so averages never scan the ratings.
Every write changes them **in the same transaction** as the rating:
- W1 adds 1 and the score;
- W2 adds the difference;
- W3 subtracts;
- W4 subtracts every rating of the user from its movie.

The increments are atomic (`SET x = x + :delta` and `$inc`). If the movie or user row is
missing, the write raises `NotFoundError` and the transaction does not commit.

With the stored average on:
- MySQL derives the average in a generated column, so its writes are unchanged;
- MongoDB's movie update becomes a pipeline update that also recomputes `average_rating`.

## Same errors from both

The contract (`IMovieWriter`) raises the same domain errors whatever the database:

| Situation | MySQL signal | MongoDB signal | Raised |
|---|---|---|---|
| Rating twice, or an existing movie/user | `IntegrityError` 1062 | `DuplicateKeyError` 11000 | `DuplicateRatingError` / `DuplicateRecordError` |
| Missing user, movie or person | `IntegrityError` 1452 (FK), or 0 rows updated | 0 documents matched | `NotFoundError` |
| A value the schema refuses | any other `IntegrityError` (e.g. a `CHECK`) | `WriteError` 121 (the validator) | `InvalidValueError` |

This lets one test suite and one benchmark run against either database.

## What proves the two are equivalent

**`make verify`: the data.** 13 checks
([DatabaseVerifier.py](../../src/reldoc/ingestion/verify/DatabaseVerifier.py)), each database
read on its own thread:

1. counts of movies, users, ratings, people, credits
2. ratings per movie
3. ratings per user
4. movie totals vs ratings, MySQL
5. user totals vs ratings, MySQL
6. movie totals vs ratings, MongoDB
7. user totals vs ratings, MongoDB
8. 200 sampled movies compared field by field
9. every rating of those movies: value and time, to the second
10. every credit of those movies: every field
11. every user's location
12. no rating with a stale copy of its user's location
13. the embedded top 10 cast is exactly the first 10 credits in page order, and the
    directors are all of them

It runs after every load, and at the end of level 2.

**`make answers`: the queries.**
- It runs R1–R9 once in each database, with the same inputs as `time`.
- It turns each result into plain values (dates as text, averages rounded to 6 decimals) and
  compares them.
- It writes the answers side by side in `data/results/<session>-answers.md`.
- If any answer differs it exits with an error, and the level stops: a time only counts if
  both answered the same.
- Levels 1 and 2 run it before and after optimizing, because the optimized SQL is different.

Sources: [benchmark/answers/](../../src/reldoc/benchmark/answers/).

Together they split the work: a broken load or write shows in `verify`, and a broken query
shows in `answers`. See [../7-defence/playbook.md](../7-defence/playbook.md).

## Related

- [queries.md](queries.md) (W1–W4) · [data-model.md](data-model.md)
