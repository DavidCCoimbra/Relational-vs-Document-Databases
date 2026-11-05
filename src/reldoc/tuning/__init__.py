"""Tuning: what can make each database faster, and the evidence of what it changed.

What: the candidate indexes, by group; the stored average, an optional schema change; and the
execution plans of R1 to R10, captured as each store really sends them.
Why: the baseline is measured first, then each change is added and measured on its own, so the
study can say what each one is worth in each database.

- `indexes/`: the index groups and how to leave exactly some of them in place.
- `average/`: adds or removes the stored average.
- `plans/`: the execution plans of the real queries.
"""
