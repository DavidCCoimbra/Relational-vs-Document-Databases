"""Time measurement.

What: `Stopwatch`, a context manager that measures the time of a block in nanoseconds.
Why: one clock for every measurement, monotonic and with the best resolution available, so the
numbers of the two databases are always taken the same way.
"""
