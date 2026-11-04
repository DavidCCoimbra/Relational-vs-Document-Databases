"""One movie and one user, as each database stores them.

What: `DatabaseRecords` reads the rows of a movie (and its genres and main cast) from MySQL and
its document from MongoDB, and the same for a user and their latest ratings.
Why: the comparison is between two models of the same data; seeing both side by side is the
quickest way to show what "embedded" and "referenced" mean.
"""
