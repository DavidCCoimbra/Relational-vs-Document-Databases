# Level 4: loading

Session `2026_11_06_002631_level-4_0a66a68886fc` (Linux campaign, [machine](README.md#the-machine)).
How much does a parallel load gain in each database? `verify` 13 of 13 after every load.

## Batch sizes

A batch-size sweep in this campaign chose **10,000 rows per batch for MySQL and 25,000 for
MongoDB** for a sequential load. These are now the fixed defaults in `AppSettings`; the
measurement is `make bench-batches`, a step of level 4.

## Parallel loads (median of 6 runs, 18 for one worker)

| Workers | MySQL | Speedup | MongoDB | Speedup |
|---|---|---|---|---|
| 1 | 19.6 s | 1.0× | 3.9 s | 1.0× |
| 2 | 14.1 s | 1.4× | 2.6 s | 1.5× |
| 4 | 12.1 s | 1.6× | 2.2 s | 1.8× |
| 8 | 11.2 s | 1.75× | 2.1 s | 1.9× |

Both stop gaining after 4 workers: the databases have 2 CPUs, so more writers only queue. MongoDB
stays about 5× faster at every worker count.

## Bulk loads and index builds

The campaign also tried MySQL bulk-load options. Turning foreign-key and unique checks off saved 6%,
and adding the foreign keys after the load cost 20% more. So the gap to MongoDB is not the checks: it
is the row-by-row inserts into 13 tables, against whole documents into 5 collections. That
experiment is no longer in the code.

It also timed each index group built from nothing. At 100k every group built in about a second or
less, so the cost of an index here is space and writes, not build time.
