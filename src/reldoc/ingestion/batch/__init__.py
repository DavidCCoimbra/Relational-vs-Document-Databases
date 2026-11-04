"""What every loader shares.

What: `BatchLoaderBase` plans the rows in `prepare`, writes them level by level in `load`, and
derives the expected counts from the plan. Each loader only says how to create its schema, how
to plan its tables and how to write one batch.
`LoadPlanBase` fixes the order of the levels (what depends on nothing, then the movies, then
what points to them); each database only fills the three slots, so the orders cannot diverge.

Why: both databases are loaded with the same batching, parallelism and order, so their load
times compare; the differences are only the ones each database really has.
"""
