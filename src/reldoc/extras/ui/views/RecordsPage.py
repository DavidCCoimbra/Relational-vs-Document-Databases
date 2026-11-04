from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, ClassVar, override

import streamlit as st

from reldoc.bootstrap.Workbench import Workbench
from reldoc.extras.ui.records.DatabaseRecords import DatabaseRecords
from reldoc.extras.ui.views.abstracts.PageBase import PageBase
from reldoc.framework.core.config.Settings import Settings

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class RecordsPage(PageBase):
    title: ClassVar[str] = "Records, live"
    icon: ClassVar[str] = ":material/table_view:"
    HEIGHT: ClassVar[int] = 520

    @override
    def render(self, session: SessionDto) -> None:
        inputs = self._reports(session.name).inputs()
        st.caption("Read now from both databases, which hold the data of the last load.")
        movie_id = st.number_input("Movie id", value=int(inputs.get("movie_id", 862)), step=1)
        user_id = st.number_input("User id", value=int(inputs.get("user_id", 1)), step=1)
        try:
            records = self._records()
            mysql_movie, mongo_movie = (
                records.mysql_movie(int(movie_id)),
                records.mongo_movie(int(movie_id)),
            )
            mysql_user, mongo_user = (
                records.mysql_user(int(user_id)),
                records.mongo_user(int(user_id)),
            )
        except Exception as error:  # noqa: BLE001 - the page says why instead of failing
            st.error(
                f"The databases do not answer ({type(error).__name__}): start them with `make up`."
            )
            return
        st.subheader("A movie: rows in MySQL, one document in MongoDB")
        left, right = st.columns(2)
        self._tables(left, "MySQL", mysql_movie)
        self._document(right, "MongoDB", mongo_movie)
        st.subheader("A user and their latest ratings")
        left, right = st.columns(2)
        self._tables(left, "MySQL", mysql_user)
        self._document(right, "MongoDB", mongo_user)

    @staticmethod
    @st.cache_resource
    def _records() -> DatabaseRecords:
        workbench = Workbench(Settings.load())
        return DatabaseRecords(workbench.mysql.engine, workbench.mongo.database)

    @classmethod
    def _tables(cls, column: Any, title: str, tables: dict[str, Any]) -> None:  # noqa: ANN401
        column.markdown(f"**{title}**")
        box = column.container(height=cls.HEIGHT)
        for name, frame in tables.items():
            box.caption(name)
            box.dataframe(frame, hide_index=True, width="stretch")

    @classmethod
    def _document(cls, column: Any, title: str, document: Any) -> None:  # noqa: ANN401
        column.markdown(f"**{title}**")
        box = column.container(height=cls.HEIGHT)
        box.json(json.loads(json.dumps(document, default=str)), expanded=2)
