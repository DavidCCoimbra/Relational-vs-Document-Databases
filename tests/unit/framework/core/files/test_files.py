from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from reldoc.framework.core.files.JsonFile import JsonFile
from reldoc.framework.core.files.RecordName import RecordName

if TYPE_CHECKING:
    from pathlib import Path


def test_a_record_name_starts_with_the_utc_time_so_names_sort_in_order() -> None:
    earlier = RecordName.of("time-100k", datetime(2026, 11, 4, 9, 5, 7, tzinfo=UTC))
    later = RecordName.of("etl_ab12", datetime(2026, 11, 4, 20, 0, 0, tzinfo=UTC))

    assert earlier == "2026_11_04_090507_time-100k"
    assert sorted([later, earlier]) == [earlier, later]


def test_a_json_file_creates_its_folder_and_writes_dates_as_text(tmp_path: Path) -> None:
    path = JsonFile.save(tmp_path / "a" / "b.json", {"at": datetime(2026, 1, 1, tzinfo=UTC)})

    assert json.loads(path.read_text(encoding="utf-8")) == {"at": "2026-01-01 00:00:00+00:00"}
