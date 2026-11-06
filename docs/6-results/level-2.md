# Level 2: the assignment, measured fully

Session `2026_11_05_151850_level-2_0a66a68886fc` (Linux campaign, [machine](README.md#the-machine)).
100 measured runs per timing, each measured twice; `verify` 13 of 13 before and after; R1–R10
the same answers.

## Times

The medians match [level 1](level-1.md) within about 5%: 30 runs were already enough, 100 make the
p95 sturdier. One repeat of 56 moved more than 10%: MongoDB's W4 after optimize (2.09 → 2.89 ms),
the noisy single-call writes again.

## Load, five times

| | MySQL | MongoDB |
|---|---|---|
| Median of 5 loads | 19.3 s | 4.1 s |

MySQL loads about 5× slower: it checks every foreign key and unique key row by row, and builds its
indexes as it goes. [Level 4](level-4.md) shows what helps.

## Storage (MB)

| | Data before | Indexes before | Data after | Indexes after |
|---|---|---|---|---|
| MySQL | 58.0 | 61.9 | 60.1 | 62.2 |
| MongoDB | 36.9 | 24.5 | 65.8 | 34.7 |

MongoDB holds the same data in about two thirds of MySQL's space, and MySQL's indexes (foreign
keys, the composite keys of the join tables) weigh as much as its data. MongoDB's "after" data
grows to 65.8 MB here because level 2 measures it on the same database the index and improvement
benches used, after the stored average was written into every movie and removed several times:
the space is not given back. [Level 3](level-3.md) rebuilds before measuring and gets 38.5 MB.

## Concurrent clients, index groups and improvements

Operations per second of the mixed workload (R1–R3, R5–R8 and the writes):

- **Before optimize MongoDB stops at about 110 ops/s**, from 4 clients up: every R8 scans the
  408k credits. Index group 1 alone takes one client from 59 to 196 ops/s.
- **Index groups, one at a time:** group 1 (MongoDB's credits) and group 2 (genre and year) carry
  the gain; groups 3 to 6 change nothing in this mix, which does not run R4, R9 or R10.
- **Writes only: no group costs measurable throughput** (every row within about 2%).
- **Improvement 2, the stored average, is the largest single gain:** 8 clients, MongoDB 926 →
  3207 ops/s, MySQL 1520 → 2422. Improvement 1 (MySQL's one-query movie page) changes little.

The same sections, with method, are in [level 3](level-3.md); the numbers agree.
