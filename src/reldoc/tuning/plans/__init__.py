"""The execution plans of R1 to R8, in both databases.

What: `PlannedOperations` runs R1 to R8 with fixed arguments on the inputs `PlanInputsFinder`
picks (the busiest user, movie and person, as a `PlanInputsDto`). `MySQLPlanCapture` and
`MongoPlanCapture` implement `IPlanCapture`: they capture each statement as the store sends it
and explain it; `MongoCommandListener` does the capturing and `MongoExplainSummary` keeps the
figures that matter.
Why: capturing what the store sends means a plan can never describe a different query from the
one being measured.
"""
