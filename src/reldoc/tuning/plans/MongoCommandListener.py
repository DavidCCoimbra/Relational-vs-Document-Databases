from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from pymongo.monitoring import CommandListener

if TYPE_CHECKING:
    from pymongo.monitoring import CommandFailedEvent, CommandStartedEvent, CommandSucceededEvent

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoCommandListener(CommandListener):
    """Keeps the reads the store sends while `active`, without the fields only a request has."""

    EXPLAINED: ClassVar[frozenset[str]] = frozenset({"aggregate", "find"})
    REQUEST_ONLY_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {"lsid", "$db", "$clusterTime", "$readPreference", "readConcern"}
    )

    def __init__(self) -> None:
        self.commands: list[MongoDocument] = []
        self.active = False

    @override
    def started(self, event: CommandStartedEvent) -> None:
        if self.active and event.command_name in self.EXPLAINED:
            fields = {k: v for k, v in event.command.items() if k not in self.REQUEST_ONLY_FIELDS}
            self.commands.append(fields)

    @override
    def succeeded(self, event: CommandSucceededEvent) -> None: ...

    @override
    def failed(self, event: CommandFailedEvent) -> None: ...
