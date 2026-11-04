"""Loading MySQL.

What: `MySQLLoader` creates the schema and writes the rows; `MySQLLoadPlan` puts the tables of
the three domains in foreign-key order; `MySQLSchema` gathers their tables and generates the SQL
script and the foreign-key statements.
Why: the main load writes into the final schema with every check on, as the application would.
`BulkLoad` lists the usual bulk-load shortcuts, measured only to know what they are worth.

Its supporting types live in `enums/`.
"""
