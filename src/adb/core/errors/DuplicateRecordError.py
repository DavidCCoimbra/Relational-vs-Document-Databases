from adb.core.errors.WorkloadError import WorkloadError


class DuplicateRecordError(WorkloadError):
    """A user, movie or credit with this ID already exists."""
