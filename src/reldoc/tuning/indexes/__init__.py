"""The candidate indexes, by group.

What: `IndexCatalog` lists the groups (`IndexGroupDto`, each with its `MySQLIndexDto` and
`MongoIndexDto`) and the ones kept in the final design. A group may be one-sided: group 1 only adds
to MongoDB what MySQL's foreign keys already index, and group 6 only adds to MySQL what MongoDB
keeps inside the movie. `MySQLIndexManager` and `MongoIndexManager` implement `IIndexManager`
through `IndexManagerBase`: leave exactly some groups in place, refresh the statistics, report
sizes.
Why: indexes are measured one group at a time; the managers only touch the indexes whose name
starts with the catalog's prefix, never those the schema creates.

Its supporting types live in `abstracts/`, `contracts/`, `dtos/`, `enums/`.
"""
