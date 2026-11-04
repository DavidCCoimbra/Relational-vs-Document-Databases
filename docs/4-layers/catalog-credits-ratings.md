# The three domains: catalog, credits, ratings

Each domain owns one part of the data from end to end: it extracts its source, transforms it,
and says how its tables are stored in MySQL and how its documents are stored in MongoDB. They
build on the [framework](framework.md) ETL contracts and are loaded together by
[ingestion](ingestion.md).

| Domain | Source | MySQL tables | MongoDB collections |
|---|---|---|---|
| [ratings](../../src/reldoc/ratings/) | MovieLens `ratings.csv`, `links.csv`; world cities CSV | `users`, `ratings` | `users`, `ratings` |
| [catalog](../../src/reldoc/catalog/) | TMDB `movies_metadata.csv`, `keywords.csv` | `movies`, 4 dictionaries, 3 link tables | `movies` |
| [credits](../../src/reldoc/credits/) | TMDB `credits.csv` | `people`, `cast_credits`, `crew_credits` | `people`, `credits` |

Each domain has the same three folders: `etl/` (the extractors and transformers), `mysql/` (the
SQLAlchemy Core tables plus the conversion of Parquet into rows) and `mongo/` (the
`$jsonSchema` validators plus the conversion of Parquet into documents).

## How it flows

The transformers run in this order (see [`PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py)).
Ratings come first, because the sample decides which movies are in scope.

```mermaid
flowchart LR
  C[clean_movies] --> S[sample_ratings] --> U[locate_users] --> B[build_movies]
  B --> BC[build_credits] --> E[embed_credits_subset] --> K[keep final tables]
```

Six tables leave the ETL, all checked by the clean gate: `movies`, `users`, `ratings`, `people`,
`cast_credits`, `crew_credits`.

## Ratings: the level and the users

- [`MovieLensExtractor`](../../src/reldoc/ratings/etl/MovieLensExtractor.py) reads the ratings
  and the links to TMDB, as they are.
- [`RatingLinker`](../../src/reldoc/ratings/etl/RatingLinker.py) keeps only the ratings whose
  movie links 1:1 to the TMDB metadata.
- [`UserSampler`](../../src/reldoc/ratings/etl/UserSampler.py) draws whole users until the
  level's number of ratings is reached (100,000 for `100k`). The same seed always draws the
  same users, and each user's history stays complete.
- [`SampleRatingsTransformer`](../../src/reldoc/ratings/etl/SampleRatingsTransformer.py) runs
  both. It hands `movie_links` and `movie_totals` to the catalog.
- [`CitiesExtractor`](../../src/reldoc/ratings/etl/CitiesExtractor.py) and
  [`LocateUsersTransformer`](../../src/reldoc/ratings/etl/LocateUsersTransformer.py) give each
  user a location:
  - MovieLens has no locations, so they are generated;
  - one of the 100 biggest cities is drawn, weighted by population;
  - the point lands a few km from the centre (normally spread, about 15 km), so users gather in
    groups that a query around a point can find.

**MySQL**: [`RatingsTables`](../../src/reldoc/ratings/mysql/RatingsTables.py).
- `users` keeps `rating_count` and `rating_sum`, plus `location`, a
  [`POINT SRID 4326`](../../src/reldoc/ratings/mysql/GeographicPoint.py) always read and written
  as (longitude, latitude).
- `ratings` has the key `(user_id, movie_id)`, so a movie cannot be rated twice.

**MongoDB**: [`UsersCollection`](../../src/reldoc/ratings/mongo/UsersCollection.py) and
[`RatingsCollection`](../../src/reldoc/ratings/mongo/RatingsCollection.py).
- Ratings are a collection of their own, keyed by `{user_id, movie_id}` as `_id`, the same as
  in MySQL.
- The one difference: each rating keeps a copy of its user's location (a
  [GeoJSON point](../../src/reldoc/ratings/mongo/GeoJsonPoint.py)). The spatial query can then
  start from `ratings` with no join. Locations never change in the workload, so the copies never
  go stale, and the verify proves it.

## Catalog: the movies

- [`TmdbExtractor`](../../src/reldoc/catalog/etl/TmdbExtractor.py) reads everything as text.
  The raw gate checks the source untouched.
- [`CleanMoviesTransformer`](../../src/reldoc/catalog/etl/CleanMoviesTransformer.py) drops rows
  with no id and repeated ids.
- [`BuildMoviesTransformer`](../../src/reldoc/catalog/etl/BuildMoviesTransformer.py):
  - types the columns;
  - joins the rating totals and the keywords;
  - parses the nested lists with [`TmdbCellParser`](../../src/reldoc/catalog/etl/TmdbCellParser.py)
    (TMDB cells hold Python literals as text).

**MySQL**: [`CatalogTables`](../../src/reldoc/catalog/mysql/CatalogTables.py) and
[`CatalogRows`](../../src/reldoc/catalog/mysql/CatalogRows.py).
- The schema is normalised. `movies` has stored `rating_count` and `rating_sum`.
- Four dictionaries: `genres` (with a unique name), `collections`, `companies`, `keywords`.
- Three link tables: `movie_genres`, `movie_companies`, `movie_keywords`.
- `CatalogRows` explodes the nested lists into rows, in foreign-key order.

**MongoDB**: [`MoviesCollection`](../../src/reldoc/catalog/mongo/MoviesCollection.py).
- One document per movie. Genres, companies, keywords and the collection are embedded.
- So are the first 10 cast members (`main_cast`) and the `directors`.
- The validator is strict (`additionalProperties: false`).

## Credits: people, cast and crew

- [`CreditsExtractor`](../../src/reldoc/credits/etl/CreditsExtractor.py) reads one text blob per
  movie.
- [`CreditsParser`](../../src/reldoc/credits/etl/CreditsParser.py) parses the blobs, on several
  processes when there are 2,000 movies or more and more than one worker. It is the most expensive step of the ETL and each movie is
  independent.
- [`BuildCreditsTransformer`](../../src/reldoc/credits/etl/BuildCreditsTransformer.py) keeps the
  in-scope movies and builds `people`, `cast_credits` and `crew_credits`. A person's name and
  gender are the ones they appear with most often.
- [`EmbedCreditsSubsetTransformer`](../../src/reldoc/credits/etl/EmbedCreditsSubsetTransformer.py)
  embeds into each movie:
  - the main cast, sorted by order, then person, then character, and cut at 10;
  - the directors, sorted by person.
- [`CreditRules`](../../src/reldoc/credits/CreditRules.py) holds the cast size and the director
  job. The ETL, the queries and the verify all read them from there, so they cannot disagree.

**MySQL**: [`CreditsTables`](../../src/reldoc/credits/mysql/CreditsTables.py).
- Cast and crew are separate tables, because their columns differ.
- Both point to `people` and `movies`. [`CreditsRows`](../../src/reldoc/credits/mysql/CreditsRows.py)
  renames `character` and `order`, which are SQL reserved words.

**MongoDB**: [`PeopleCollection`](../../src/reldoc/credits/mongo/PeopleCollection.py) and
[`CreditsCollection`](../../src/reldoc/credits/mongo/CreditsCollection.py).
- One `credits` collection holds cast and crew, told apart by `type`.
- The `_id` is the TMDB credit id.

## Design choices and why

- **The domains are vertical slices.** Everything about a messy source (corrupt rows, text
  lists, 0 for unknown) stays in its domain, so the databases only see clean, typed data.
- **Every cleaning decision is a named transformer.** Each one can be tested on its own, and
  the manifest lists the ones that ran.
- **Both sides read the same Parquet tables.** Only the shape changes (rows or documents), not
  the values.
- **The copies in MongoDB are deliberate:** the main cast and the directors in each movie, and
  the location in each rating. They are the document model the study compares. Each copy is
  checked by the verify.

## Where to look when something breaks

| Symptom | Look at |
|---|---|
| A movie is missing or has wrong fields | `BuildMoviesTransformer`, `TmdbCellParser`, then `CatalogRows` or `MoviesCollection.plan` |
| MongoDB refuses a document | the `SCHEMA` of that collection |
| The embedded cast does not match the credits | `EmbedCreditsSubsetTransformer` and `CreditRules` |
| Wrong number of ratings | `UserSampler`, and `DataLevel.rating_target` |
| Users in strange places | `LocateUsersTransformer`; MySQL axis order in `GeographicPoint` |

Related: [entities](../1-domain/entities.md), [datasets](../1-domain/datasets.md),
[data model](../5-databases/data-model.md), [spatial](../5-databases/spatial.md).
