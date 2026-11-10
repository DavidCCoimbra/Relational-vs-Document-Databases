"""Abstract bases: the code their subclasses share.

What: `IndexManagerBase`, the steps of `set_groups`: which indexes to drop and create, timed.
Why: both managers compare the wanted indexes with those in place the same way; each subclass
only says how its database drops and creates one.
"""
