from adb.core.errors.WorkloadError import WorkloadError


class NotFoundError(WorkloadError):
    """The user, movie, person or rating does not exist."""
