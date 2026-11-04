"""Loading MongoDB.

What: `MongoLoader` creates each collection with its validator and inserts the documents;
`MongoLoadPlan` lists the collections of the three domains and the order they are written in.
Why: the order is the same as in MySQL, so both loads do equivalent work and their times compare.
"""
