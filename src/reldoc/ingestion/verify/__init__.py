"""The evidence that both databases hold the same data.

What: `DatabaseVerifier` compares counts, rating totals, a sample of movies field by field
(with every rating and credit of those movies) and every user's location, and checks two MongoDB
copies against their source: the cast embedded in each movie, exactly as the movie page orders
it, and the location kept in each rating. It reads through one
`IVerifyReader` per database (`MySQLVerifyReader`, `MongoVerifyReader`) and writes a
`VerifyReportDto` of `VerifyCheckDto`.
Why: a comparison of two databases only means something if both hold the same data; this is the
check run after every load.

Its supporting types live in `contracts/`, `dtos/`.
"""
