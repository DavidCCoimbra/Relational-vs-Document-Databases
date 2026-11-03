from adb.core.errors.ADBError import ADBError


class WorkloadError(ADBError):
    """An operation of the workload failed. The transaction has been rolled back."""
