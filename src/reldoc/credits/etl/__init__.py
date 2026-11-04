"""Credits ETL: from the TMDB credits CSV to people, cast and crew.

What and in what order:

- `CreditsExtractor`: reads `credits.csv`, one row per movie.
- `CreditsParser`: parses each movie's cast and crew text, on several processes when it pays.
- `BuildCreditsTransformer`: keeps the in-scope movies and builds `people`, `cast_credits` and
  `crew_credits`. A person's name and gender are the ones they appear with most often.
- `EmbedCreditsSubsetTransformer`: adds the first cast members and the directors to each movie.

Why: parsing is CPU-bound and each movie is independent, so it splits across processes with no
change in the result; everything after it is plain, testable table work.
"""
