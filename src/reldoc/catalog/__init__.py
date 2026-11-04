"""Catalog domain: movies and what describes them (genres, collections, companies, keywords).

Source: TMDB metadata. Planned contents (F1/F2):

- `model.py`: domain models (`@dataclass(frozen=True, slots=True)`).
- `etl.py`: extractor and transformers for this source.
- `store.py`: port (abstract class) with the workload operations on this domain.
- `mysql/`: schema (SQLAlchemy Core), loader and store adapter.
- `mongo/`: `$jsonSchema` validator, loader and store adapter.
"""
