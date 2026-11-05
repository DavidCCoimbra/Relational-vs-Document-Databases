from __future__ import annotations

from typing import Any, override
from unittest.mock import MagicMock

import pytest

from reldoc.workload.composition.ComposedStoreBase import ComposedStoreBase


class FakeStore(ComposedStoreBase):
    @override
    def close(self) -> None: ...


@pytest.fixture
def parts() -> tuple[MagicMock, MagicMock, MagicMock]:
    return MagicMock(), MagicMock(), MagicMock()


READS: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = [
    ("search_movies", ("query",), {}),
    ("top_movies_by_genre", ("Drama",), {"min_ratings": 10, "limit": 5}),
    ("ratings_per_year", (), {}),
    ("user_stats", (1,), {"top_genres": 3}),
    ("movie_page", (862,), {}),
    ("user_history", (1,), {"limit": 10}),
    ("filmography", (31,), {}),
    ("nearby_genres", ("query",), {}),
    ("nearby_pairs", ("query",), {}),
]
WRITES: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = [
    ("add_user", (1, "location"), {}),
    ("rate_movie", ("command",), {}),
    ("update_rating", (1, 862, "rating"), {}),
    ("delete_rating", (1, 862), {}),
    ("delete_user", (1,), {}),
    ("add_movie", ("command",), {}),
]
PROBES: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = [
    ("total_mismatches", (), {}),
    ("contention", (), {}),
    ("movie_rating_count", (862,), {}),
    ("set_rating_count_unsafely", (862, 0), {}),
    ("increment_rating_count", (862,), {}),
    ("delete_movie", (862,), {}),
    ("connect", (), {}),
]


@pytest.mark.parametrize(("part", "calls"), [(0, READS), (1, WRITES), (2, PROBES)])
def test_every_operation_goes_to_the_part_that_owns_it(
    parts: tuple[MagicMock, MagicMock, MagicMock],
    part: int,
    calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]],
) -> None:
    store = FakeStore(*parts)

    for name, args, kwargs in calls:
        result = getattr(store, name)(*args, **kwargs)

        owner = getattr(parts[part], name)
        owner.assert_called_once_with(*args, **kwargs)
        if name in {n for n, _, _ in READS} | {
            "total_mismatches",
            "contention",
            "movie_rating_count",
        }:
            assert result is owner.return_value
        others = [p for i, p in enumerate(parts) if i != part]
        assert all(not getattr(other, name).called for other in others)


def test_the_three_contracts_are_covered_completely() -> None:
    from reldoc.workload.contracts.IProbedStore import IProbedStore  # noqa: PLC0415

    required = set(IProbedStore.__abstractmethods__) - {"close"}

    assert required == {n for calls in (READS, WRITES, PROBES) for n, _, _ in calls}
