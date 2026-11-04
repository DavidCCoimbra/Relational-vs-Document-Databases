"""Configuration and the values shared across the project.

What: one settings class per section, read from the environment, then `.env`, then the defaults.
Why: no setting is read anywhere else; each class validates its types at start-up and is
immutable, so a run never changes its configuration halfway.

- `Settings`: the three sections together, loaded once with `Settings.load()` and passed along.
- `AppSettings`: data directories, seeds, level, batch sizes, workers (prefix `RELDOC_`).
- `MySQLSettings`, `MongoSettings`: how to reach each database.
- `SettingsConfig`: the reading rules all the sections share.
- `Target`: the two databases being compared.
- `DataLevel`: the dataset size (100k, 1m, 10m, full).

Its supporting types live in `enums/`.
"""
