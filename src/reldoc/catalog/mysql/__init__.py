"""The catalog in MySQL.

What: the normalised schema and the conversion of the Parquet `movies` table into its rows.
Why: the relational side keeps one row per fact: dictionaries for genres, companies, keywords and
collections, and link tables for the many-to-many relations.

- `CatalogTables`: the eight tables, registered in the shared metadata.
- `CatalogRows`: explodes the nested lists into dictionaries, movies and link tables, in
  foreign-key order.
"""
