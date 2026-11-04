from __future__ import annotations

from enum import StrEnum


class BulkLoad(StrEnum):
    """An experiment beside the main result, never the default: the main load writes into the
    final schema with every check on, as the application would."""

    NONE = "none"
    CHECKS_OFF = "checks-off"
    """`foreign_key_checks` and `unique_checks` off in every session that writes."""
    CONSTRAINTS_AFTER = "constraints-after"
    """Checks off and tables created without foreign keys, which are added at the end with the
    checks back on, inside the timed load."""
