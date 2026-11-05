"""Any read, with any inputs, run now in both databases: what each returns, receives and plans.

What: `PlaygroundQueries` turns `PlaygroundInputsDto` into R1 to R10 against a store; `QueryProbe`
runs one in each database, timing it, keeping what the store sent (the SQL, the MongoDB command)
and asking each engine for its plan, as a `ProbedCallDto`. `QuerySource` shows the code of each
read and write, in both stores.
Why: the measured inputs are fixed; trying other ones, and seeing the very statement and plan
behind an answer, is how the comparison is explained and defended. Nothing here is recorded.

Its supporting types live in `dtos/`.
"""
