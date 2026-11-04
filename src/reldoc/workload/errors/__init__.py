"""The errors of the workload operations.

What: `WorkloadError`, raised when an operation failed and was rolled back, and its subclasses:
`NotFoundError`, `InvalidValueError`, `DuplicateRecordError` and `DuplicateRatingError`.
Why: both adapters raise the same errors for the same failure, so a caller (the simulated
clients, the tests) handles a MySQL and a MongoDB failure alike, without the drivers' errors.
"""
