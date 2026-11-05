"""The pages of the results app, one question each.

What: every page extends `PageBase` and draws one session: `OverviewPage` (the sessions and the one
chosen), `TimesPage` (each query and write before and after), `AnswersPage` (what each query
returned in both databases), `VerifyPage` (the same data, and the load), `StepsPage` (the steps and
their logs), `ComparePage` (two sessions, and what changed in their code), `HistoryPage` (one query
across sessions), `MeasurementsPage` (storage, concurrency and plans of level 2), `PlaygroundPage`
(any read with any inputs, live, with what each database received and its plan) and `RecordsPage`
(a movie and a user, live from both databases).
Why: one page per question keeps each short, and adding one is a new class in the list.

Its supporting types live in `abstracts/`.
"""
