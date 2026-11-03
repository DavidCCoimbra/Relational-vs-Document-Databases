from adb.core.errors.WorkloadError import WorkloadError


class InvalidValueError(WorkloadError):
    """The request is invalid. Checked before reaching either database, so both behave the same."""
