from collections.abc import Sequence
from typing import Any

try:
    from .base_router import BaseRouter
except ImportError:
    from base_router import BaseRouter


class StaticPriorityRouter(BaseRouter):
    """Baseline: always picks the highest-priority gateway, keeps context rail."""

    def __init__(self, gateway_names: Sequence[str], rail_names: Sequence[str]):
        super().__init__("Static-Priority", gateway_names, rail_names)

    def route(self, context: Any, now: float) -> tuple[str, str]:
        rail = getattr(context, "rail", self.rail_names[0])
        return (rail, self.gateway_names[0])