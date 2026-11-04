"""Timing the index groups.

What: `IndexBuildTimer` builds a group from nothing, the only comparable start, and keeps the
median of the repeats.
Why: the build cost is an extra fact about each index, not part of the workload.
"""
