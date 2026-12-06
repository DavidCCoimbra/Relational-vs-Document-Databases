# reldoc: MySQL vs MongoDB on the same movie data

A comparative study of MySQL and MongoDB with the same data: TMDB movies and credits, MovieLens
ratings (sampled to 100,000) and GeoNames cities (to place each user). Both databases are built,
loaded, verified as equivalent, queried (R1 to R10) and written to (W1 to W4), then measured
before and after the indexes and improvements chosen for each.

The point of the study: with the same data, the same questions and the same machine, any
difference measured comes from the engine and its data model (tables and joins against
documents with embedded copies), and from what each one gains with its own tuning.

This page shows how to set it up and run it. [`docs/explainer/index.html`](docs/explainer/index.html)
explains the domain, the architecture, each layer and the results, interactive and offline in a
browser.

## Setup

Needs Docker, [uv](https://docs.astral.sh/uv/) and Kaggle credentials in `~/.kaggle`.

```sh
make env      # .env with generated secrets
make install  # Python dependencies
make data     # the datasets from Kaggle, checked against data/raw.sha256
make build    # the client image
make up       # MySQL and MongoDB
```

### Getting the data

`make data` downloads two Kaggle datasets into `data/raw/` and checks them against
`data/raw.sha256`. It needs, once per machine:

1. **uv** on the `PATH`. Install it with `curl -LsSf https://astral.sh/uv/install.sh | sh`,
   then open a new terminal; `uvx --version` must answer.
2. **A Kaggle API token.** On kaggle.com, sign in, then *Settings* → *API* → *Create New Token*.
   Keep it in one of these places:
   - a token string: save it in `~/.kaggle/access_token`, or export `KAGGLE_API_TOKEN=<token>`;
   - a downloaded `kaggle.json`: move it to `~/.kaggle/kaggle.json`.

   Then `chmod 600 ~/.kaggle/*`: the file is a secret, and the CLI refuses one others can read.
3. **The rules of both datasets accepted** on their Kaggle pages ([movies](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset),
   [cities](https://www.kaggle.com/datasets/marcobics/world-cities-database)) if Kaggle asks,
   or the download answers 403.

If `make data-check` reports a mismatch, the datasets changed upstream since the project was
made; the results would not be comparable.

On Linux, Docker must run without `sudo`: `sudo usermod -aG docker $USER`, then log out and in
(`docker ps` must answer). The Makefile uses the native engine (`DOCKER_CONTEXT=default`), never
Docker Desktop.

## How to run

Six levels (0 to 5), from what the class needs to the research campaign. Each runs on its own, and every
run is a new session kept as history. A run that stopped halfway is continued by the next one,
from the step where it stopped; `FRESH=1` starts over instead. Every report lands in
`data/manifests/`, and each level keeps its progress and the log of every step in its session
folder there.

| Level | Command | Question it answers | Time | Machine |
|---|---|---|---|---|
| 0. Quick | `make level-0` | Just what the assignment asks: verify, then the time of each query and write before and after optimizing, 30 runs each | about 6 min | any |
| 1. Class | `make level-1` | Does it work, and what does each query and write cost, before and after optimizing? | minutes | any |
| 2. Assignment | `make level-2` | Everything the assignment asks: plans, storage, concurrency and the cost of indexes on writes, before and after | about 1 h | any |
| 3. Fair method | `make level-3` | Are the numbers trustworthy? Level 2 with a quiet machine, settled loads, more blocks, the database's CPU | about 3 h | Linux |
| 4. Loading | `make level-4` | How much does a parallel load gain in each database? Sequential against parallel loads, interleaved | about 35 min | Linux |
| 5. Robustness | `make level-5` | Do the conclusions hold with another sample, and with each layer of durability? | about 3.5 h | Linux |

`RUN_DRY=1 scripts/run.sh N` lists a level's steps without running them.

The final campaign behind the report (`make level-full`, session
`data/manifests/2026_11_14_140921_level-full_205d7b82f511`, on the Linux machine):

| Level | Time |
|---|---|
| 1. Class | 10 min |
| 2. Assignment | 2 h 31 min |
| 3. Fair method | 6 h 02 min |
| 4. Loading | 5 h 38 min |
| 5. Robustness | 3 h 21 min |
| **Total** | **17 h 42 min** |

Each level ends by printing its results, also kept in `data/results/<session>.md`. `make help`
lists the other commands; [the explainer](docs/explainer/index.html) explains every step and every
number.

## Adding to the project

`make new` adds a query, a write, or movie columns from the CSV, in both databases at once. It
asks one question at a time with menus (arrows move, space ticks, Enter chooses), shows the SQL,
the MongoDB pipeline and every file it will change, and writes nothing until you say yes.

| To add | In `make new` | What you get |
|---|---|---|
| A query | Add a query | Ready ones (top movies by a value; count, total or average per genre, year, language; columns from several tables, with the joins written for you, as a list or per group) or an empty one whose SQL and pipeline you write. It is timed and compared with the others: `make answers`. |
| A write | Add a change to the data | Ready ones (change a movie's value, move a user, rename a genre), each timed as W6, W7, ... and tried on both databases (`make time`, then `make verify`), or an empty one inside its transaction. |
| CSV data | Add movie columns taken from the CSV | A movie column (e.g. `video`), or a list as a new table: `countries` and `movie_countries` in MySQL, an array in MongoDB. Then `make rebuild`. |
| A new table | Add a new table from the CSV | Tick `movies_metadata.csv` columns: a `movie_...` table with one row per movie, linked by `movie_id`; in MongoDB embedded in each movie or in its own collection. Then `make rebuild`; the joins and `make map` know it. |

- `make map`: the tables, their columns and foreign keys, and the MongoDB documents.
  `make map JOIN="people ratings"` writes the joins between tables, in SQL and as `$lookup`s.
- `make new-undo`: puts back every file the last `make new` changed.
- `make help-all` lists the same steps as commands with options (`new-read`, `new-write`,
  `new-column`, `new-list`, `new-table`).

### Types and operations

`TYPE=` of a movie column, and the types in `COLUMNS=` of a table:

| Type | MySQL | MongoDB |
|---|---|---|
| `int` | `INTEGER` (up to about 2.1 billion) | `int` |
| `bigint` | `BIGINT` | `long` |
| `float` | `DOUBLE` | `double` |
| `str` | `VARCHAR(255)` | `string` |
| `bool` | `BOOLEAN` | `bool` |

`make new-read` with `GROUP=`, by source (`FROM=movies`, the default, or `FROM=ratings`):

| | `FROM=movies` | `FROM=ratings` |
|---|---|---|
| `GROUP=` | `language`, `year`, `genre` | `year`, `rating`, `user_id`, `movie_id` |
| Values for `AGG=` | `rating_count`, `rating_sum`, `runtime`, `budget`, `revenue`, `tmdb_vote_average`, `tmdb_vote_count`, `tmdb_popularity` | `rating` |
| `FILTER=` | `genre`, `year`, `language`, `min_ratings` | `user_id`, `movie_id`, `year` |

| `AGG=name=...` | Result | Example |
|---|---|---|
| `count` | rows in the group | `movies=count` |
| `sum:value` | the total | `revenue=sum:revenue` |
| `avg:value` | the average, nulls left out | `runtime=avg:runtime` |
| `min:value`, `max:value` | the smallest, the largest | `longest=max:runtime` |
| `ratio:top/bottom` | the sum of one over the sum of the other | `average=ratio:rating_sum/rating_count` |

Several measures go in one `AGG=`, separated by commas. `ORDER="name asc|desc"` sorts by the group
or a measure (`desc` by default) and breaks ties by the group; `LIMIT=` keeps the first rows.

`PARAMS=` of `make new-write` takes the project's types: `UserId`, `MovieId`, `PersonId`,
`GenreId`, `Rating`, `GeoPoint`.

### Examples

One of each kind. Add `DRY=1` to any of them first: it lists the files that would change and
writes nothing. `make new-undo` puts the files back.

**A query**: the five original languages with the most movies.

```bash
make new-read OP=R11 NAME=languages GROUP=language AGG="movies=count" ORDER="movies desc" LIMIT=5
make answers
make time
```

The SQL sorts by the count and breaks ties by language (`ORDER BY movies DESC, language`), and the
pipeline does the same (`$sort` on `movies` then `_id`), so both databases return the same order.

**A write**: move a user to another place, in one transaction in each database.

```bash
make new-write NAME=move_user PARAMS="user_id: UserId, location: GeoPoint"
make check
```

It creates `_move_user()` in `MySQLMovieWriter.py` and `MongoMovieWriter.py` for you to fill in.
In MongoDB it must also change the location copied into each of the user's ratings. `make new`,
then "Add a change to the data", has the same write already written.

**A movie column**: the profit of each movie.

```bash
make new-column NAME=profit TYPE=bigint EXPR='movies["revenue"] - movies["budget"]'
make rebuild
make verify
```

`budget` and `revenue` are `BIGINT`, so the profit is too: as `INTEGER`, a value over about
2.1 billion fails with MySQL error `1264 Out of range`. A budget or revenue of 0 means unknown,
so that profit is null. `make verify` shows both databases hold the same value, not that the
formula is right: check one known movie by hand.

**A list**: the production countries of each movie.

```bash
make new-list NAME=countries
make rebuild
make verify
```

In MySQL, a `countries` table and a `movie_countries` link table; in MongoDB, an array in each movie.

**A table**: CSV columns in a table of their own, one row per movie.

```bash
make new-table NAME=movie_details COLUMNS="video:bool, homepage:str" MONGO=embed
make rebuild
make verify
```

In MySQL, a `movie_details` table linked by `movie_id`; in MongoDB, embedded in each movie, or
in its own collection with `MONGO=collection`. To read it, `make new`, "Add a query", "Show
columns from several tables", and tick `movies` and `movie_details`.

## Sources

- TMDB and MovieLens: [The Movies Dataset](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) on Kaggle.
- Cities: the GeoNames `cities15000` extract, [World Cities Database](https://www.kaggle.com/datasets/marcobics/world-cities-database) on Kaggle, CC BY 4.0, data by [GeoNames](https://www.geonames.org/).
