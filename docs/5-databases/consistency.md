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

**Tested in both databases** by
[test_writes.py](../../tests/integration/workload/test_writes.py) (`make test-integration`, with
the data loaded): W1 to W4 commit whole, and a write that fails halfway leaves no trace. Each
database has a case that fails after a change:
- **MySQL**, a rating by a missing user: the movie's totals are already updated when the user's
  update finds no row; the movie page reads the same afterwards.
- **MongoDB**, a rating of a missing movie: the rating is already inserted when the movie's
  update finds no document; the user has no rating afterwards.

A duplicate rating and a movie with a missing person roll back the same way.

## W1 step by step

Both start from the same call and end in the same state or the same domain error.

**MySQL**: the totals first, then the insert.
The insert's foreign keys take shared locks on the movie and the user. If two clients rated the
same movie, both would then try to upgrade those locks to update the totals, and deadlock.
Updating the totals first takes the exclusive locks at once.

```mermaid
sequenceDiagram
    autonumber
    participant Caller as caller, store.rate_movie(command)
    participant W as MySQLMovieWriter
    participant RP as RetryPolicy
    participant DB as MySQL
    Caller->>W: entry: rate_movie(command)
    W->>RP: run(attempt)
    loop until commit, or 20 attempts
        RP->>DB: engine.begin()
        W->>DB: UPDATE movies SET totals + 1, + score
        alt 0 rows
            W-->>Caller: exit: NotFoundError (movie), rolled back
        end
        W->>DB: UPDATE users SET totals + 1, + score
        alt 0 rows
            W-->>Caller: exit: NotFoundError (user), rolled back
        end
        W->>DB: INSERT INTO ratings
        alt deadlock 1213 or lock wait 1205
            DB-->>RP: error, rolled back
            RP->>RP: count a conflict, back off with jitter, retry
        else committed
            DB-->>W: commit
        end
    end
    alt IntegrityError 1062
        W-->>Caller: exit: DuplicateRatingError
    else IntegrityError 1452
        W-->>Caller: exit: NotFoundError
    else any other IntegrityError
        W-->>Caller: exit: InvalidValueError
    else
        W-->>Caller: exit: None: rating and both totals committed
    end
```

**MongoDB**: the user's location first, because the rating stores a copy of it.

```mermaid
sequenceDiagram
    autonumber
    participant Caller as caller, store.rate_movie(command)
    participant W as MongoMovieWriter
    participant S as session, read concern snapshot
    participant DB as MongoDB replica set
    Caller->>W: entry: rate_movie(command)
    W->>S: start_session, with_transaction
    loop the driver retries a transient write conflict
        S->>DB: find_one users _id, location
        alt no user
            W-->>Caller: exit: NotFoundError (user), aborted
        end
        S->>DB: insert_one ratings, with the location copied
        S->>DB: update_one movies inc totals
        S->>DB: update_one users inc totals
        alt 0 matched
            W-->>Caller: exit: NotFoundError, aborted
        end
        alt write conflict
            DB-->>S: transient error, aborted
            S->>W: attempt again, counted as a conflict
        else committed
            DB-->>S: commit, w majority, journal
        end
    end
    alt DuplicateKeyError 11000
        W-->>Caller: exit: DuplicateRatingError
    else WriteError 121, the validator
        W-->>Caller: exit: InvalidValueError
    else
        W-->>Caller: exit: None: rating and both totals committed
    end
```

Code: `rate_movie`, `_adjust_totals` and `_transaction` in
[MySQLMovieWriter.py](../../src/reldoc/workload/mysql/MySQLMovieWriter.py) and
[MongoMovieWriter.py](../../src/reldoc/workload/mongo/MongoMovieWriter.py).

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

- counts (1); ratings per movie and per user (2, 3); stored totals against the ratings, in each
  database (4 to 7);
- 200 sampled movies field by field (8), with every rating, value and time to the second (9), and
  every credit, every field (10);
- every user's location (11); no rating with a stale copy of it (12); the embedded top 10 cast
  exactly as the first 10 credits in page order, and all the directors (13).

It runs after every load, and at the end of level 2.

**`make answers`: the queries.**
- It runs R1–R10 once in each database, with the same inputs as `time`.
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
