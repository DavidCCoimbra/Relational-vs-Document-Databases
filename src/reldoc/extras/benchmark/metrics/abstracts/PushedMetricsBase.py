from __future__ import annotations

import logging
import threading
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar, Self

from prometheus_client import CollectorRegistry, push_to_gateway

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from types import TracebackType

logger = logging.getLogger(__name__)

type Push = Callable[[CollectorRegistry], None]


class PushedMetricsBase(ABC):
    PUSH_EVERY_S: ClassVar[float] = 1.0

    def __init__(
        self,
        gateway: str,
        *,
        grouping: Mapping[str, str] | None = None,
        registry: CollectorRegistry | None = None,
        push: Push | None = None,
    ) -> None:
        self._gateway = gateway
        self._grouping = dict(grouping or {})
        self._registry = registry or CollectorRegistry()
        self._push = push or self._push_to_gateway
        self._stop = threading.Event()
        self._pusher: threading.Thread | None = None
        self._unreachable = False

    @property
    @abstractmethod
    def job(self) -> str:
        """The Pushgateway group these metrics replace on every push."""

    @property
    def registry(self) -> CollectorRegistry:
        return self._registry

    def start(self) -> Self:
        self._pusher = threading.Thread(target=self._push_until_stopped, daemon=True)
        self._pusher.start()
        return self

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._stop.set()
        if self._pusher is not None:
            self._pusher.join()
        self.push_once()

    def push_once(self) -> None:
        try:
            self._push(self._registry)
        except OSError:
            if not self._unreachable:
                logger.warning(
                    "the Pushgateway at %s does not answer: start it with make up-obs",
                    self._gateway,
                )
            self._unreachable = True

    def _push_until_stopped(self) -> None:
        while not self._stop.wait(self.PUSH_EVERY_S):
            self.push_once()

    def _push_to_gateway(self, registry: CollectorRegistry) -> None:
        push_to_gateway(self._gateway, job=self.job, registry=registry, grouping_key=self._grouping)
