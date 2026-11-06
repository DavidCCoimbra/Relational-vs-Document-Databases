# Level 5: do the conclusions hold?

Session `2026_11_06_020408_level-5_0a66a68886fc` (Linux campaign, [machine](README.md#the-machine)).
Each part changes one condition and measures again. `verify` 13 of 13 after every load; every
repeated median within 10%.

Its summary file shows only the newest concurrency report of the session; the numbers below are
read from each experiment's own report (`data/manifests/`, named in each step's log).

## Another sample (seed 7, optimized)

A different 100k ratings, so different users, movies and inputs:

| | R9 MySQL | R9 MongoDB | R10 MySQL | R10 MongoDB |
|---|---|---|---|---|
| Seed 42 ([level 1](level-1.md)) | 19.3 | 114.7 | 430 | 190 |
| Seed 7 | 37.8 | 222.6 | 952 | 355 |

The times change with the sample; **the winner of every read and write does not** (MySQL for R4,
R5, R7–R9; MongoDB for R1–R3, R6, R10 and the writes).

## Drift and cold cache (ops/s, 8 clients)

| | MySQL | MongoDB |
|---|---|---|
| 8 samples after a load | 1269–1274 | 112–117 |
| 3 samples after a restart | 1241–1243 | 120–121 |

No drift over time, and a cold start costs MySQL about 2.5%: at 100k the data is back in memory
within the first seconds.

## Durability (writes only, ops/s)

| | MySQL 1 client | MySQL 8 | MongoDB 1 | MongoDB 8 |
|---|---|---|---|---|
| Full (binlog + flush at commit / journal + majority) | 186 | 1147 | 363 | 1104 |
| MySQL without binlog | 671 | 3099 | 363 | 1103 |
| Relaxed (no flush at commit / no journal) | 1579 | 3481 | 1532 | 3863 |

**The binlog alone costs MySQL more than half its write throughput.** With equal durability the
two are close at 8 clients; with it relaxed both are about 3× faster. The project's default is
full durability on both sides.

## Cores (ops/s, optimized, best client count)

| Database CPUs | MySQL | MongoDB |
|---|---|---|
| 1 | 1597 | 1836 |
| 2 | 2735 | 3628 |
| 4 | 3191 | 5698 |

MongoDB scales further with cores: from 2 to 4 it gains 57%, MySQL 17%.

## Network (ops/s, 8 clients)

Docker's bridge network and the host network give the same numbers within 2% (MySQL about 1460,
MongoDB 905–939): the network is not a factor on one machine.
