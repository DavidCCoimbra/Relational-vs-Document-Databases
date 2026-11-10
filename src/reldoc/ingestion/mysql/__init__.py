"""Loading MySQL.

What: `MySQLLoader` creates the schema and writes the rows; `MySQLLoadPlan` puts the tables of
the three domains in foreign-key order; `MySQLSchema` gathers their tables and generates the SQL
script and the foreign-key statements.
Why: the load writes into the final schema with every check on, as the application would.
"""
