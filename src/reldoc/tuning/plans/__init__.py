"""The execution plans of R1 to R10, in both databases.

What: `PlannedOperations` runs R1 to R10 with fixed arguments on the inputs `PlanInputsFinder`
picks (the busiest user, movie and person, and the busiest user's location as the centre of R9, as a
`PlanInputsDto`). `MySQLPlanCapture` and
`MongoPlanCapture` implement `IPlanCapture`: given a store the engine kit built, they capture each
statement as it is sent and explain it; `MongoCommandListener` does the capturing and
`MongoExplainSummary` keeps the figures that matter.
Why: capturing what the store sends means a plan can never describe a different query from the
one being measured.

Its supporting types live in `contracts/`, `dtos/`.
"""
