# First run on a Mac (level 1, before the fixes)

Kept for history: the first level 1 after the statistics fix, on a Mac. The official numbers are
the Linux campaign of 5–6 November, in [the overview](README.md).

Session `2026_11_04_220611_level-1_9f6ae4b39926`, 100k ratings, on a Mac with Docker Desktop.
The full tables are in
`data/results/2026_11_04_220611_level-1_9f6ae4b39926.md` (on the Mac)
and the charts are in the `-figures/` folder next to it. Level 1 runs on any machine, so these
numbers show trends, not official results. The pinned and repeated runs are levels 3 to 6, on
Linux (see [run levels](../3-data-flow/run-levels.md)).

## First: are the numbers comparable?

Yes. A time only counts if both databases did the same work.

- **Same data:** `verify` passed 13 of 13 checks. They cover the counts, the totals, 200 movies
  field by field, the 1798 ratings and 8260 credits of those movies, user locations, and the
  copies inside Mongo documents. See [consistency](../5-databases/consistency.md).
- **Same answers:** `answers` gives the same result for R1 to R9 in both databases, before and
  after optimizing.
- **Fresh statistics:** the load ends with `ANALYZE TABLE` in MySQL and a plan cache clear in
  Mongo, so the "before" column is not slowed by stale optimizer statistics. See
  [ingestion](../4-layers/ingestion.md).

## Reads (median ms, 30 runs)

| Query | MySQL before → after | Mongo before → after | Faster after | Why |
|---|---|---|---|---|
| R1 genre + year | 2.11 → 0.40 | 5.36 → 0.26 | Mongo | group 2 index: genre, then date |
| R2 genre by average | 3.49 → 0.33 | 10.38 → 0.26 | Mongo | stored average plus its index |
| R3 top of genre | 2.05 → 0.94 | 6.12 → 0.71 | Mongo | same as R2 |
| R4 ratings per year | 15.78 → 16.04 | 33.24 → 31.95 | MySQL | no kept index; both scan all ratings |
| R5 user stats | 5.67 → 5.32 | 7.86 → 7.50 | MySQL | primary keys only; nothing to add |
| R6 movie page | 0.71 → 0.50 | 0.24 → 0.15 | Mongo | Mongo reads one document |
| R7 user history | 0.78 → 0.75 | 2.67 → 2.38 | MySQL | the history index (group 3) is not kept |
| R8 filmography | 0.72 → 0.68 | 61.40 → 1.70 | MySQL | MySQL's foreign key already indexes it; Mongo needs group 1 |
| R9 nearby genres | 19.74 → 8.55 | 95.72 → 56.29 | MySQL | spatial index; Mongo pays a join per rating |

### What stands out

- **The embedded document wins when one document is the answer.** R6 in Mongo is a single
  read of the movie. MySQL needs joins to genres, cast and directors, even as one query.
- **Joins are where Mongo pays.** R9 finds 4,442 ratings within 100 km, spread over 3,760
  movies. The `$lookup` to the movies takes about 56 of the 60 ms in the explain plan. Grouping
  by movie before the join removed only 15% of the lookups and was dropped. The other fix would
  be copying genre names into each rating; it was rejected because it moves cost to every write
  and adds another copy to keep in sync. See [queries](../5-databases/queries.md).
- **R5 shows that the shape of the join matters.** Mongo went from 36 ms to 7.5 ms by sending
  the user's movies to `$lookup` as one array, a single `$in`, instead of one lookup per rating.
- **R8 shows the parity rule.** MySQL creates an index for each foreign key on its own; Mongo
  has nothing until group 1 adds `credits.person_id`. Before that, R8 in Mongo scans the 408k
  credits.
- **The spatial index pays in both:** 2.3× in MySQL, 1.7× in Mongo. In MySQL, R9 without fresh
  statistics took about 1 s; that was an artefact, now fixed.

## Writes (median ms)

| Write | MySQL before → after | Mongo before → after |
|---|---|---|
| W1 rate | 3.62 → 3.33 | 4.39 → 2.76 |
| W2 change rating | 3.69 → 3.26 | 2.68 → 1.97 |
| W3 delete rating | 3.15 → 2.95 | 2.15 → 1.96 |
| W4 delete user | 2.93 → 2.75 | 2.90 → 2.22 |

Mongo writes faster. A likely reason: MySQL checks the foreign keys of each insert and delete,
and Mongo has none to check. This was not measured apart.
The "after" column should be slightly slower, since there are more indexes and a stored average
to maintain. It comes out faster because the optimized run comes second, with warmer caches,
and these differences are within run-to-run noise. The real cost of indexes on writes is
measured on its own by the writes-only benchmarks of level 2 (see
[indexes](../5-databases/indexes.md)).

## Load

MySQL 8.3 s, Mongo 2.2 s. MySQL checks foreign keys and unique keys during the load, and the
batch sizes differ between the two. The assignment only asks for the ETL to work, so this is
reported but not tuned at this level; level 4 compares bulk-load options.

## Caveats

- Mac and Docker Desktop: the CPU is shared with the client and the OS.
- Linux against Mac: compare ratios (MySQL ÷ MongoDB, before ÷ after), never milliseconds. The
  Linux runs keep turbo and SMT off and pin each side to its cores, so their absolute times are
  about twice the Mac's, with the same ratios.
- One session only. Medians over 30 runs make the reads stable, but take differences under about
  10% as equal (the summary prints "same").
- R4 and R7 have indexes in the catalog (groups 4 and 3) that are not kept. They are measured
  one group at a time by `bench-indexes` (level 2), not here.
