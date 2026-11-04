"""Ratings ETL: from the MovieLens CSV files to the sampled ratings and their totals.

What and in what order:

- `MovieLensExtractor`: reads `ratings.csv` and `links.csv`.
- `RatingLinker`: keeps the ratings whose movie links 1:1 to the TMDB metadata.
- `UserSampler`: draws whole users until the level's number of ratings is reached.
- `SampleRatingsTransformer`: runs both and produces `ratings`, `users`, `movie_totals` and
  `movie_links`, which the catalog and credits domains need.
- `LinkedRatingsDto`: what the linker hands to the sampler.

Why: sampling whole users keeps each user's history intact, and the same seed
always draws the same users, so each level contains the smaller ones.

Its supporting types live in `dtos/`.
"""
