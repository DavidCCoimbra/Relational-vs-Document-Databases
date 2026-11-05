"""The results of every level, to browse and compare, in a Streamlit app (`make ui`).

What: `ResultsApp` lists the sessions `SessionCatalog` finds in `data/manifests` and shows one at
a time through its pages: the time of each query before and after, the answers side by side,
verify and the load, the steps and their logs, a comparison of two sessions, the level 2
measurements and the same records read live from both databases. `SessionReports` reads one
session's reports and `ResultCharts` draws them with the colours of the dashboards.
Why: every number lives in a JSON report; this puts them where they can be read, compared and
shown in class, without changing how anything is measured.

- `sessions/`: the sessions on disk and the reports of one.
- `views/`: one page per question (not `pages/`: Streamlit would load that folder by itself).
- `charts/`: the charts, in the same colours everywhere.
- `records/`: a movie and a user, as each database stores them.
- `walkthrough/`: a command, one class at a time through the layers.
- `library/`: the docs and a class diagram of the code, read inside the app.
- `playground/`: any read, run now in both databases, with what each received and planned.
"""
