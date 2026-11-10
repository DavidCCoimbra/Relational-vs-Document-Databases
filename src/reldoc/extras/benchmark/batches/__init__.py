"""The batch size each loader uses.

What: `BatchSizeMeasurement` loads the whole dataset with each batch size, one worker, both
databases interleaved, and `BatchSizeSweep` keeps one `BatchSampleDto` per load and picks the size
with the lowest median for each database. The outcome is a `BatchSizeOutcomeDto`.
Why: the batch sizes in `AppSettings` (10,000 rows for MySQL, 25,000 for MongoDB) come from this
measurement on the machine of the study, not from a guess.

Its supporting types live in `dtos/`.
"""
