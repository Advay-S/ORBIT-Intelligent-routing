from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any


class BaseRouter(ABC):
    """Abstract Base Class interface for all ORBIT payment routers."""

    def __init__(self, name: str, gateway_names: Sequence[str], rail_names: Sequence[str]): 
        self.name = name
        self.gateway_names = list(gateway_names)
        self.rail_names = list(rail_names)

    @abstractmethod
    def route(self, context: Any, now: float) -> tuple[str, str]:
        """Select a payment gateway and rail given transaction context and current simulation time."""
        pass

    def update(
        self,
        context: Any,
        rail : str , 
        gateway: str,
        success: bool,
        latency_ms: float,
        now: float,
        error_code: str | None = None,
    ) -> None:
        """Feedback loop to update model metrics post-transaction execution."""
        pass
