"""Extra runs of the simulated clients.

What: `SettleMeasurement` runs the workload, uncounted, after a load (`SettleRoundDto` per round,
`SettleOutcomeDto` in all): MongoDB is about 10% slower right after a bulk load and levels off
after about 40 minutes. `LostUpdateMeasurement` shows that a read-add-write without a
transaction loses updates in both databases and the atomic increment does not
(`LostUpdateResultDto`). `ThreadClientExecution` runs the clients in this process, which the
live dashboards need.
Why: they explain the method and the defence, not the comparison itself.

Its supporting types live in `dtos/`.
"""
