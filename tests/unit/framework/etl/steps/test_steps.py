from __future__ import annotations

import numpy as np
import pandas as pd

from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.etl.dtos.RunContextDto import RunContextDto
from reldoc.framework.etl.steps.DriverRows import DriverRows
from reldoc.framework.etl.steps.KeepTablesTransformer import KeepTablesTransformer

CONTEXT = RunContextDto(seed=42, level=DataLevel.BASE, code_version="test")


def test_keep_tables_drops_the_intermediate_ones() -> None:
    tables = {"movies": pd.DataFrame(), "tmp": pd.DataFrame(), "ratings": pd.DataFrame()}

    kept = KeepTablesTransformer(["movies", "ratings"]).transform(tables, CONTEXT)

    assert list(kept) == ["movies", "ratings"]


def test_driver_rows_turns_each_row_into_a_dict() -> None:
    df = pd.DataFrame({"id": [1, 2], "title": ["A", "B"]})

    assert DriverRows.of(df) == [{"id": 1, "title": "A"}, {"id": 2, "title": "B"}]


def test_driver_rows_turns_every_kind_of_null_into_none() -> None:
    df = pd.DataFrame({"a": pd.array([1, None], dtype="Int64"), "b": [np.nan, 1.5]})

    assert DriverRows.of(df) == [{"a": 1, "b": None}, {"a": None, "b": 1.5}]


def test_driver_rows_turns_arrays_and_nested_values_into_plain_lists() -> None:
    df = pd.DataFrame({"genres": [np.array(["Drama", "Comedy"])], "meta": [{"tags": ("x", None)}]})

    assert DriverRows.of(df) == [{"genres": ["Drama", "Comedy"], "meta": {"tags": ["x", None]}}]


def test_driver_rows_turns_numpy_scalars_into_python_values() -> None:
    df = pd.DataFrame({"values": pd.Series([[np.int64(3), np.str_("ab"), np.float64(1.5)]])})

    rows = DriverRows.of(df)

    assert rows == [{"values": [3, "ab", 1.5]}]
    assert [type(value) for value in rows[0]["values"]] == [int, str, float]
