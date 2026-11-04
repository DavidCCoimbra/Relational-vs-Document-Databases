"""Catalog ETL: from the TMDB CSV files to the `movies` table.

What and in what order:

- `TmdbExtractor`: reads `movies_metadata.csv` and `keywords.csv`, all as text.
- `CleanMoviesTransformer`: drops corrupted and repeated ids.
- `BuildMoviesTransformer`: types the columns, joins the ratings totals and keywords, and
  parses the nested lists. Needs `movie_links` and `movie_totals` from the ratings domain.
- `TmdbCellParser`: parses the TMDB cells, which hold Python literals as text.

Why: extraction keeps the source as it is (the raw gate checks it untouched); every cleaning
decision is a named, testable transformer.
"""
