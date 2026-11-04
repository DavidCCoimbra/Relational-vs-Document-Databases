"""Ratings ETL: from the MovieLens CSV files to the sampled ratings and their totals.

What and in what order:

- `MovieLensExtractor`: reads `ratings.csv` and `links.csv`.
- `RatingLinker`: keeps the ratings whose movie links 1:1 to the TMDB metadata.
- `UserSampler`: draws whole users until the level's number of ratings is reached.
- `SampleRatingsTransformer`: runs both and produces `ratings`, `users`, `movie_totals` and
  `movie_links`, which the catalog and credits domains need.
- `CitiesExtractor`: reads the GeoNames cities (name, country, population, coordinates).
- `LocateUsersTransformer`: gives each user a location near a real city.
- `LinkedRatingsDto`: what the linker hands to the sampler.

Why: sampling whole users keeps each user's history intact, and the same seed
always draws the same users, so each level contains the smaller ones. MovieLens has no
locations, so each user gets one generated from the GeoNames cities: one of the 100 biggest,
drawn by its population, then a point a few km from its centre (normally spread, about 15 km).
Only the biggest cities, so users gather in groups that a query around a point can find. The
same seed always gives the same points.

Its supporting types live in `dtos/`.
"""
