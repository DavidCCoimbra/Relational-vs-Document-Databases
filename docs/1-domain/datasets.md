# Datasets

Three public sources, each downloaded from Kaggle by `make data`.

| Source | Files used | What it gives | Read by |
|---|---|---|---|
| **TMDB**, from [The Movies Dataset](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) | `movies_metadata.csv`, `keywords.csv`, `credits.csv` | movies, genres, collections, companies, keywords; cast and crew | [`TmdbExtractor`](../../src/reldoc/catalog/etl/TmdbExtractor.py), [`CreditsExtractor`](../../src/reldoc/credits/etl/CreditsExtractor.py) |
| **MovieLens**, in the same Kaggle dataset | `ratings.csv`, `links.csv` | user ratings (0.5 to 5 stars, with a timestamp); the link from MovieLens ids to TMDB ids | [`MovieLensExtractor`](../../src/reldoc/ratings/etl/MovieLensExtractor.py) |
| **GeoNames** `cities15000`, from [World Cities Database](https://www.kaggle.com/datasets/marcobics/world-cities-database) (CC BY 4.0) | `world-cities-database.csv` | city name, country, population, coordinates | [`CitiesExtractor`](../../src/reldoc/ratings/etl/CitiesExtractor.py) |

The cities file has Italian column headers (`Città`, `Popolazione`, …). The extractor keeps five
of them and renames them to English.

## Where the data lives

- `data/raw/`: the CSVs exactly as downloaded. They are never modified.
- [`data/raw.sha256`](../../data/raw.sha256): the SHA-256 of every CSV. `make data-check` (also run
  by `make data`) fails if any file differs, so every machine uses the same input.
- `data/clean/<level>-s<seed>/`: the Parquet set the ETL produces, one folder per data level and
  sample seed, for example `100k-s42`.

## How the 100,000 ratings are drawn

The data level sets how many ratings to keep
([`DataLevel`](../../src/reldoc/framework/core/config/enums/DataLevel.py)): `100k`, `1m`, `10m` or
`full`. The default is `100k`, the one the assignment asks for.

1. **Link.** [`RatingLinker`](../../src/reldoc/ratings/etl/RatingLinker.py) keeps only ratings
   whose movie maps one-to-one to a TMDB movie that survived cleaning. Movies with an ambiguous
   link are dropped.
2. **Sample whole users.** [`UserSampler`](../../src/reldoc/ratings/etl/UserSampler.py) shuffles
   the users with the sample seed and adds whole users until the count is exactly the target.
   - **Why whole users:** each user's history stays complete, so per-user queries (R5, R7) mean
     something.
   - **Why a seed:** the same seed always draws the same users. The default is 42
     (`RELDOC_SAMPLE_SEED`); level 5 repeats the measurements with seed 7.
3. **Keep only rated movies.** [`BuildMoviesTransformer`](../../src/reldoc/catalog/etl/BuildMoviesTransformer.py)
   keeps the movies that have at least one sampled rating. At 100k that is about 10,300 movies
   and 1,092 users. Credits are built only for those movies.
4. **Check the count.** The clean gate's `RowCountCheck` requires exactly the target number of
   ratings ([`PipelineFactory.clean_checks`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py)).

## Where the user locations come from

MovieLens has no locations, but the professor asked for a spatial query. So each user gets a
generated point ([`LocateUsersTransformer`](../../src/reldoc/ratings/etl/LocateUsersTransformer.py)):

- take the **100 most populous** GeoNames cities;
- give each user one of them, drawn with probability proportional to population;
- move the point a random distance from the city centre, normally distributed with σ = 15 km,
  in a random direction.

Using only big cities makes users cluster, so a "ratings near a point" query (R9) finds real
groups. The points come from the same seed, so they are repeatable.

See [entities](entities.md) for what each table holds, and [pipeline](../3-data-flow/pipeline.md)
for the order of the steps.
