from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.extras.benchmark.metrics.GaugePush import GaugePush
from reldoc.framework.core.config.enums.Target import Target
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.answers.dtos.AnswerDto import AnswerDto
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.ingestion.verify.dtos.VerifyCheckDto import VerifyCheckDto


class PrometheusSnapshot:
    """A state pushed once, for the dashboard to show until the next one replaces it."""

    @staticmethod
    def answers(gateway: str, answers: Sequence[AnswerDto], *, state: str) -> None:
        GaugePush(
            gateway,
            "answer_same",
            "1 when both databases return the same result",
            ["kind"],
            grouping={"state": state},
        ).send({(answer.operation,): float(answer.same) for answer in answers})

    @staticmethod
    def verify(gateway: str, checks: Sequence[VerifyCheckDto]) -> None:
        GaugePush(gateway, "verify_passed", "1 when the check passed", ["check"]).send(
            {(check.name,): float(check.passed) for check in checks}
        )

    @staticmethod
    def indexes(workbench: Workbench) -> None:
        gateway = workbench.settings.app.pushgateway
        in_place: dict[tuple[str, ...], float] = {}
        sizes: dict[tuple[str, ...], float] = {}
        for kit in workbench.kits:
            manager = kit.index_manager()
            current = manager.current()
            sizes[(kit.target.value,)] = manager.size_bytes()
            for group in IndexCatalog.GROUPS:
                indexes = group.mysql if kit.target is Target.MYSQL else group.mongo
                if indexes:
                    key = (kit.target.value, str(group.number), group.title)
                    in_place[key] = float(all(index.name in current for index in indexes))
        GaugePush(
            gateway,
            "index_group_in_place",
            "1 when every index of the group is in place",
            ["target", "group", "title"],
        ).send(in_place)
        GaugePush(gateway, "index_bytes", "Bytes all indexes take", ["target"]).send(sizes)
