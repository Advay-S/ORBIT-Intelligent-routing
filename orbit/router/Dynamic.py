from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

try:
    from .base_router import BaseRouter
except ImportError:
    from base_router import BaseRouter

try:
    from sklearn.ensemble import RandomForestClassifier
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


class RandomForestBatchRouter(BaseRouter):
    """Offline batch ML baseline: Random Forest trained on warmup data."""

    def __init__(self, gateway_names: Sequence[str], rail_names: Sequence[str]):
        super().__init__("Random-Forest-ML", gateway_names, rail_names)
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required")
        self.model = RandomForestClassifier(n_estimators=50, random_state=42)
        self.is_trained = False

    def _extract_features(self, context: Any) -> np.ndarray:
        def value(name, default):
            if isinstance(context, Mapping):
                return context.get(name, default)
            return getattr(context, name, default)

        network = value("network", "4G")
        rail = value("rail", "UPI")
        issuer = value("issuer_bank", "SBI")
        amount = float(value("amount_inr", value("amount", 1000.0)))
        categories = (
            (network, ("2G", "4G", "5G", "WIFI")),
            (rail, ("UPI", "CARDS", "NETBANKING", "IMPS", "WALLETS", "BNPL_EMI")),
            (issuer, ("SBI", "HDFC", "ICICI", "AXIS", "KOTAK", "BOB", "PNB",
                      "UNION_BANK", "YES_BANK", "IDFC_FIRST", "INDUSIND",
                      "CANARA_BANK", "AU_SFB", "OTHERS")),
        )
        one_hot = [float(v == c) for v, choices in categories for c in choices]
        return np.asarray([[np.log1p(max(0.0, amount)) / np.log1p(500_000.0), *one_hot]], dtype=float)

    def route(self, context: Any, now: float) -> tuple[str, str]:
        rail = getattr(context, "rail", self.rail_names[0])
        if not self.is_trained:
            return (rail, self.gateway_names[0])
        X = self._extract_features(context)
        probs = self.model.predict_proba(X)
        best_class = int(self.model.classes_[int(np.argmax(probs[0]))])
        return (rail, self.gateway_names[best_class % len(self.gateway_names)])

    def train_offline(self, historical_records: list) -> None:
        X, y = [], []
        for rec in historical_records:
            X.append(self._extract_features(rec.context)[0])
            gw_idx = self.gateway_names.index(rec.gateway) if rec.gateway in self.gateway_names else 0
            y.append(gw_idx if rec.success else (gw_idx + 1) % len(self.gateway_names))
        if X and len(set(y)) > 1:
            self.model.fit(np.array(X), np.array(y))
            self.is_trained = True