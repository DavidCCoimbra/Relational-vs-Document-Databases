from __future__ import annotations

import ast
from typing import Any

import pandas as pd


class TmdbCellParser:
    @staticmethod
    def pairs(value: Any) -> list[dict[str, Any]]:  # noqa: ANN401 - CSV cell
        if not isinstance(value, str):
            return []

        return [{"id": int(item["id"]), "name": item["name"]} for item in ast.literal_eval(value)]

    @staticmethod
    def collection(value: Any) -> dict[str, Any] | None:  # noqa: ANN401 - CSV cell
        parsed = ast.literal_eval(value) if isinstance(value, str) else None

        if not isinstance(parsed, dict):
            return None

        return {"id": int(parsed["id"]), "name": parsed["name"]}

    @staticmethod
    def positive_int(series: pd.Series[str]) -> pd.Series[int]:
        numbers = pd.to_numeric(series, errors="coerce")

        return numbers.where(numbers > 0).round().astype("Int64")
