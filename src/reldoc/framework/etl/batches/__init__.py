"""Batched writes, the same for both databases.

What: `BatchWriter` writes tables level by level (for the foreign keys), in batches, on one or
more threads. `TablePlanDto` is the rows of one table, ready for the driver.
Why: both loaders split and parallelise the work the same way, so the load times compare.

Its supporting types live in `dtos/`.
"""
