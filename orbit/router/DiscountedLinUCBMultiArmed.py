import math
from collections.abc import Sequence
from typing import Any

import numpy as np

try:
    from .base_router import BaseRouter
except ImportError:
    from base_router import BaseRouter


class DiscountedLinUCBRouter(BaseRouter):
    """Contextual bandit with discounted state (Russac et al., NeurIPS 2019).

    joint=True: arms are (rail, gateway) pairs — the paper's contribution.
    joint=False: arms are gateways only — the sequential ablation.
    """

    def __init__(
        self,
        gateway_names: Sequence[str],
        rail_names: Sequence[str],
        alpha: float = 0.5,
        gamma: float = 0.995,
        d: int = 12,
        joint: bool = True,
    ):
        name = "Discounted-LinUCB-Joint" if joint else "Discounted-LinUCB-Sequential"
        super().__init__(name, gateway_names, rail_names)
        self.alpha = alpha
        self.gamma = gamma
        self.d = d
        self.joint = joint
        if joint:
            self.arms = [f"{r}:{g}" for r in rail_names for g in gateway_names]
        else:
            self.arms = list(gateway_names)
        self.A = {arm: np.identity(d) for arm in self.arms}
        self.b = {arm: np.zeros((d, 1)) for arm in self.arms}

    def _get_context_vector(self, context: Any) -> np.ndarray:
        issuer = getattr(context, "issuer_bank", "UNKNOWN")
        network = getattr(context, "network", "4G")
        hour = getattr(context, "hour_of_day", 12)
        amount = float(getattr(context, "amount_inr", 1000.0))
        issuer_map = {"SBI": 0, "HDFC": 1, "ICICI": 2, "AXIS": 3, "KOTAK": 4}
        issuer_onehot = [1.0 if issuer_map.get(issuer) == i else 0.0 for i in range(5)]
        issuer_other = 1.0 if issuer not in issuer_map else 0.0
        network_2g = 1.0 if network == "2G" else 0.0
        network_4g = 1.0 if network == "4G" else 0.0
        hour_sin = math.sin(2 * math.pi * hour / 24)
        hour_cos = math.cos(2 * math.pi * hour / 24)
        amount_log = math.log1p(amount) / math.log1p(500_000)
        features = [
            1.0,
            *issuer_onehot,
            issuer_other,
            network_2g,
            network_4g,
            hour_sin,
            hour_cos,
            amount_log,
        ]
        return np.array(features, dtype=float).reshape(-1, 1)

    def route(self, context: Any, now: float) -> tuple[str, str]:
        x = self._get_context_vector(context)
        context_rail = getattr(context, "rail", self.rail_names[0])
        if self.joint:
            eligible = getattr(context, "eligible_rails", (context_rail,))
            if isinstance(eligible, str):
                eligible = (eligible,)
            eligible_arms = [f"{r}:{g}" for r in eligible for g in self.gateway_names]
        else:
            eligible_arms = list(self.gateway_names)
        scores = {}
        for arm in eligible_arms:
            A_inv = np.linalg.inv(self.A[arm])
            theta = A_inv.dot(self.b[arm])
            variance = x.T.dot(A_inv).dot(x).item()
            confidence = self.alpha * math.sqrt(max(variance, 0.0))
            exploitation = theta.T.dot(x).item()
            scores[arm] = exploitation + confidence
        best = max(scores, key=scores.get)
        if self.joint:
            rail, gateway = best.split(":", 1)
        else:
            rail, gateway = context_rail, best
        return (rail, gateway)
    
    @staticmethod
    def _compute_reward(success: bool, error_code: str | None) -> float | None:
        if success:
            return 1.0
        if error_code is None:
            return 1.0
        if error_code in ("Z9", "Z7"):
            return None  # customer-caused: discard
        if error_code in ("U28", "U30", "GATEWAY_DOWN", "GATEWAY_ERROR"):
            return 0.0
        if error_code == "U69":
            return 0.3
        return 0.0

    def update(self, context, rail, gateway, success, latency_ms, now, error_code=None):
        reward = self._compute_reward(success, error_code)
        if reward is None:
            return
        x = self._get_context_vector(context)
        arm = f"{rail}:{gateway}" if self.joint else gateway
        self.A[arm] = (
            self.gamma * self.A[arm]
            + (1.0 - self.gamma) * np.identity(self.d)
            + x.dot(x.T)
        )
        self.b[arm] = self.gamma * self.b[arm] + reward * x