from adb.core.errors.WorkloadError import WorkloadError


class DuplicateRatingError(WorkloadError):
    """This user has already rated this movie."""
