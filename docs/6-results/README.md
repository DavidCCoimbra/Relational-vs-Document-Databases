# Results: the Linux campaign

`make level-full MAX=5` ran levels 1 to 5 in one go, from 5 November 15:07 to 6 November 11:25
(about 20 h), on code `0a66a68886fc`. Every level finished and no step failed. This is the set of
numbers to quote; each level has its own page below.

| Level | Session | What it answers | Page |
|---|---|---|---|
| 1 | `2026_11_05_150749_level-1_0a66a68886fc` | what each query and write costs, before and after | [level 1](level-1.md) |
| 2 | `2026_11_05_151850_level-2_0a66a68886fc` | the assignment: 100 runs, loads, storage, concurrency, index groups | [level 2](level-2.md) |
| 3 | `2026_11_05_174910_level-3_0a66a68886fc` | the same with method: quiet machine, settling, database CPU | [level 3](level-3.md) |
| 4 | `2026_11_06_002631_level-4_0a66a68886fc` | each engine at its best: batch sizes, parallel and bulk loads, index builds | [level 4](level-4.md) |
| 5 | `2026_11_06_020408_level-5_0a66a68886fc` | robustness: another sample, drift, durability, cores, network | [level 5](level-5.md) |

The full tables are in `data/results/<session>.md` (and `-figures/`, `-answers*.md`), and every
session opens in the results app (`make ui`).

## The machine

| | |
|---|---|
| CPU | Intel i9-14900KF, SMT off, turbo off, governor `performance` (`make cpu-quiet`) |
| Databases | MySQL 8.4.13 and MongoDB 8.2, each limited to 2 CPUs, pinned to P-cores 0 and 2 |
| Client | pinned to P-cores 8 and 10; monitoring off |
| Data | 100k ratings, sample seed 42 (seed 7 in level 5's first part) |
| MySQL | binlog on, `innodb_flush_log_at_trx_commit=1`, 1 GB buffer pool, statistics sampled over 1000 pages |
| MongoDB | `w: majority`, journal on, one-node replica set |

Turbo off makes every time about twice what a laptop gives (see the [Mac run](mac-first-run.md));
compare machines by ratios, never milliseconds.

## Can the numbers be trusted?

- **Same data, every time:** `verify` passed 13 of 13 checks after every load, in every level.
- **Same answers:** R1 to R10 gave the same result in both databases, before and after optimize,
  in levels 1, 2 and 3.
- **They repeat:** each timing was measured twice in the same session. Levels 3 and 5: every median
  within 10%. Levels 1 and 2: one of 56 each moved, both MongoDB writes of about 2–3 ms (W2 −15%,
  W4 +38%); the journal flush makes MongoDB's single-call write times the noisiest numbers.
- **Across levels:** levels 1, 2 and 3 give the same medians within about 5% (level 3 slightly
  faster MySQL reads, after its settle step warms the cache).

## What the campaign shows

1. **Reads with the right index: MongoDB is faster** on everything that reads one document or a
   range of them (R1, R2, R3, R6). **Reads that join or aggregate many ratings: MySQL is faster**
   (R4, R5, R7, R8, R9), from 1.1× (R5) to 6× (R9).
2. **R10 (7 joins in MySQL, one `$lookup` in MongoDB) is where the models differ most:** MongoDB
   2.3× faster after optimize, because the joins MySQL does on every read were done once, when the
   movie document was built.
3. **Indexes matter more than the engine.** Before optimize, MySQL's R10 takes 4.8 s and MongoDB's
   R8 120 ms (a credits scan); one index group each takes them to 430 ms and 3.4 ms.
4. **Writes: MongoDB about 2× faster** one at a time (3 vs 6 ms), and the index groups cost no
   measurable write throughput at this size.
5. **Durability is the biggest single lever on writes:** MySQL's binlog alone cuts write throughput
   to a third ([level 5](level-5.md)).
6. **Under load MongoDB scales further with cores**: 5.7k against 3.2k operations per second at
   4 cores and 16 clients.
