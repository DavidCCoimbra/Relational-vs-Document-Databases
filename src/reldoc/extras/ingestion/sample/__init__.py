"""How much a level's sample depends on its seed.

What: `SampleChecker` draws the same level with several seeds and compares each sample with the
population: mean rating, users and movies held, and how well it keeps the ranking of the movies.
Each result is a `SampleStatsDto`.
Why: the levels are samples, so the results only generalise if another seed would give the same
picture. No database is involved: it is the data, before any load.

Its supporting types live in `dtos/`.
"""
