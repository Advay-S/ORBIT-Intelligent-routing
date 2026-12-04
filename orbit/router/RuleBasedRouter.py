from collections import deque
from collections.abc import Mapping, Sequence
from typing import Any

try:
    from .base_router import BaseRouter
except ImportError:
    from base_router import BaseRouter


class RuleBasedCircuitBreakerRouter(BaseRouter):
    """Reactive: tracks rolling failure rate, trips circuit on outages."""

    def __init__(
        self,
        gateway_names: Sequence[str],
        rail_names: Sequence[str],
        failure_threshold: float = 0.20,
        cooldown: float = 15.0,
        eval_window: int = 10,
    ):
        super().__init__("Circuit-Breaker", gateway_names, rail_names)
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown
        self.eval_window = eval_window
        self.failure_counts = {gw: 0 for gw in gateway_names}
        self.total_counts = {gw: 0 for gw in gateway_names}
        self.tripped_until = {gw: 0.0 for gw in gateway_names}
        self.failure_history = {gw: deque(maxlen=eval_window) for gw in gateway_names}
        self.gateway_health: dict[str, dict[str, Any]] = {}

    def set_gateway_health(self, gateway_health, now):
        self.gateway_health = {gw: dict(st) for gw, st in gateway_health.items()}

    @staticmethod
    def _is_down(status):
        state = status.get("state", "HEALTHY")
        return getattr(state, "value", state) == "DOWN"

    def route(self, context: Any, now: float) -> tuple[str, str]:
        rail = getattr(context, "rail", self.rail_names[0])

        healthy = [
            gw for gw in self.gateway_names
            if not self._is_down(self.gateway_health.get(gw, {}))
            and now >= self.tripped_until[gw]
            and not self.gateway_health.get(gw, {}).get("tripped", False)
            and int(self.gateway_health.get(gw, {}).get("queue_length", 0))
                < max(1, int(self.gateway_health.get(gw, {}).get("capacity", 1)) // 4)
        ]
        if healthy:
            best = min(healthy, key=lambda gw: int(self.gateway_health.get(gw, {}).get("queue_length", 0))
                       / max(1, int(self.gateway_health.get(gw, {}).get("capacity", 1))))
            return (rail, best)

        available = [
            gw for gw in self.gateway_names
            if not self._is_down(self.gateway_health.get(gw, {}))
            and now >= self.tripped_until[gw]
        ]
        if available:
            return (rail, min(available, key=lambda gw: int(self.gateway_health.get(gw, {}).get("queue_length", 0))))

        non_down = [gw for gw in self.gateway_names if not self._is_down(self.gateway_health.get(gw, {}))]
        if non_down:
            return (rail, min(non_down, key=lambda gw: self.tripped_until[gw]))
        if not self.gateway_health:
            return (rail, self.gateway_names[0])
        raise RuntimeError("No non-down gateway available")

    def update(self, context, rail, gateway, success, latency_ms, now, error_code=None):
        self.total_counts[gateway] += 1
        gw_failure = not success and (error_code is None or error_code.startswith("GATEWAY_"))
        if gw_failure:
            self.failure_counts[gateway] += 1
        history = self.failure_history[gateway]
        history.append(gw_failure)
        if len(history) == self.eval_window:
            fail_rate = sum(history) / len(history)
            if fail_rate >= self.failure_threshold:
                self.tripped_until[gateway] = now + self.cooldown
                self.failure_counts[gateway] = 0
                self.total_counts[gateway] = 0
                history.clear()
