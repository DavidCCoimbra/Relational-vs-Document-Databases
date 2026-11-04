"""The candidate indexes, by group.

What: `IndexCatalog` lists the groups (`IndexGroupDto`, each with its `MySQLIndexDto` and
`MongoIndexDto`) and the ones kept in the final design. `MySQLIndexManager` and
`MongoIndexManager` implement `IIndexManager`: leave exactly some groups in place, refresh the
statistics, report sizes.
Why: indexes are measured one group at a time; the managers only touch the indexes whose name
starts with the catalog's prefix, never those the schema creates.

Its supporting types live in `contracts/`, `dtos/`, `enums/`.
"""
