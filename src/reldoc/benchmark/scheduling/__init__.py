"""The order of the runs.

What: `BalancedOrder` holds the rules every schedule shares: an even number of blocks, each
database first half of the time, a seed per run. `ConcurrencySchedule` and `StateSchedule` build
the runs (`PlannedConcurrencyRunDto`, `PlannedStateRunDto`) from a seed.
Why: machine drift and cache warmth must affect both databases alike, and a seeded order can be
repeated exactly.

Its supporting types live in `dtos/`.
"""
