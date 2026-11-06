# Level 4: each engine at its best

Session `2026_11_06_002631_level-4_0a66a68886fc` (Linux campaign, [machine](README.md#the-machine)).
Did each database get a fair setup for loading? `verify` 13 of 13 after every load.

## Batch sizes (the sweep)

The sweep chose **10,000 rows per batch for MySQL and 25,000 for MongoDB**; the levels after it
load with those (`use_thresholds`).

## Parallel loads (median of 6 runs, 18 for one worker)

| Workers | MySQL | Speedup | MongoDB | Speedup |
|---|---|---|---|---|
| 1 | 19.6 s | 1.0× | 3.9 s | 1.0× |
| 2 | 14.1 s | 1.4× | 2.6 s | 1.5× |
| 4 | 12.1 s | 1.6× | 2.2 s | 1.8× |
| 8 | 11.2 s | 1.75× | 2.1 s | 1.9× |

Both stop gaining after 4 workers: the databases have 2 CPUs, so more writers only queue. MongoDB
stays about 5× faster at every worker count.

## Bulk-load options for MySQL (one worker)

| Variant | Median |
|---|---|
| Normal | 19.7 s |
| Foreign-key and unique checks off during the load | 18.4 s (−6%) |
| Foreign keys added after the load | 23.7 s (+20%) |

Turning the checks off saves little, and adding the foreign keys afterwards costs more than it
saves, because MySQL then rebuilds and checks every key at once. The gap to MongoDB is not the
checks: it is the row-by-row inserts into 13 tables with their indexes, against whole documents
into 5 collections.

## Index build times (seconds, from nothing)

| Group | MySQL | MongoDB |
|---|---|---|
| 1 FK parity | 0 (MySQL has them already) | 1.05 |
| 2 genre and year | 0.04 | 0.14 |
| 3 user history | 0.15 | 0.22 |
| 4 ratings per year | 0.17 | 0.21 |
| 5 near a point | 0.20 | 0.33 |
| 6 movie page | 1.22 | 0 (MySQL only) |

At 100k every group builds in about a second or less: index cost here is about space and writes,
not build time.
