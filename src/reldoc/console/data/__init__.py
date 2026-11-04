"""Console commands about the data: checking the stack, loading and comparing.

- `DoctorCommand` (`doctor`): checks MySQL and MongoDB (replica set); with `--redis`, the extra
  cache too.
- `ETLCommand` (`etl`): runs the ETL pipeline.
- `VerifyCommand` (`verify`): compares the contents of the two databases.
- `SchemaSqlCommand` (`schema-sql`): prints the MySQL schema as a SQL script.
"""
