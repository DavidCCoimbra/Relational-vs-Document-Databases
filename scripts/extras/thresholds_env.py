"""Prints the batch sizes a level's sweep chose, as shell exports for the steps that follow.

    eval "$(python3 -I scripts/extras/thresholds_env.py --level 1m)"

The latest `*_thresholds-*.json` of that level wins (the names start with the time). Nothing
is written anywhere: the sweep's result is data, and the commands that need it receive it in
their environment.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

MANIFESTS = Path("data/manifests")


def latest_sweep(level: str) -> tuple[Path, dict[str, object]]:
    candidates = sorted(MANIFESTS.glob("*_thresholds-*.json"), key=lambda p: p.name)
    for path in reversed(candidates):
        report = json.loads(path.read_text(encoding="utf-8"))
        if report.get("level") == level and report.get("status", "succeeded") == "succeeded":
            return path, report
    msg = f"no finished thresholds manifest for level {level} in {MANIFESTS}"
    raise SystemExit(msg)


def main() -> None:
    arguments = sys.argv[1:]
    if len(arguments) != 2 or arguments[0] != "--level":  # noqa: PLR2004 - two words
        raise SystemExit(__doc__)
    path, report = latest_sweep(arguments[1])
    print(f"export RELDOC_MYSQL_BATCH_SIZE={report['batch_size_mysql']}")  # noqa: T201
    print(f"export RELDOC_MONGO_BATCH_SIZE={report['batch_size_mongo']}")  # noqa: T201
    print(f"echo 'batch sizes from {path.name}'")  # noqa: T201


if __name__ == "__main__":
    main()
