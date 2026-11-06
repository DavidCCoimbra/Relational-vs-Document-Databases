# Level 3: the same, with method

Session `2026_11_05_174910_level-3_0a66a68886fc` (Linux campaign, [machine](README.md#the-machine)).
Before each half a `preflight` checked the machine was quiet (turbo, SMT, governor, pinned cores)
and a `settle` ran the workload unmeasured to warm both caches. `time` kept the database's CPU per
call (`--detailed`); 100 measured runs, each timing twice. `verify` 13 of 13 at every check; R1–R10
the same answers.

## Times: the steadiest of the campaign

**Every repeated median within 10%.** The numbers match [level 1](level-1.md) within about 5%; the
warm cache after `settle` makes MySQL's small reads a little faster (R1 after 1.03 ms against
1.29, R2 0.92 against 1.16, R7 1.76 against 2.03). The conclusions do not move: the same winner
for every operation.

## Storage (MB), each half on a fresh load

| | Data before | Indexes before | Data after | Indexes after |
|---|---|---|---|---|
| MySQL | 58.0 | 61.9 | 58.0 | 62.3 |
| MongoDB | 37.0 | 24.1 | 38.5 | 31.1 |

Optimizing adds about 7 MB of indexes to MongoDB (the kept groups and the stored average's) and
almost nothing to MySQL, whose foreign-key indexes already covered most of what the groups add.

## Concurrent clients (ops/s, mixed workload, uniform movies)

| Clients | MySQL before | MySQL after | MongoDB before | MongoDB after |
|---|---|---|---|---|
| 1 | 351 | 508 | 58 | 917 |
| 4 | 1074 | 1806 | 119 | 2522 |
| 16 | 1363 | 2772 | 119 | 3696 |
| 32 | 1368 | 2843 | 123 | 3707 |

- Both stop growing at about 16 clients: the databases have 2 CPUs.
- MongoDB before optimize is held at about 120 ops/s by R8's credits scan; after, it leads at every
  client count.
- Popular and uniform movies give the same numbers: at 100k everything fits in memory, so which
  movies are asked for does not matter yet.

## Index groups and improvements

The same picture as [level 2](level-2.md): group 1 (MongoDB 60 → 196 ops/s with one client) and
group 2 carry the gain, groups 3–6 do not show in this mix, no group costs write throughput, and
the stored average (improvement 2) takes 8 clients from 953 to 3236 ops/s in MongoDB and from 1525
to 2413 in MySQL (both improvements against none).
