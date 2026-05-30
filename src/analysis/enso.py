import logging
from enum import Enum
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

logger = logging.getLogger(__name__)


class ENSOState(str, Enum):
    EL_NINO = "el_nino"
    LA_NINA = "la_nina"
    NEUTRAL = "neutral"


class AlertLevel(str, Enum):
    NONE = "none"
    ATTENTION = "attention"
    WARNING = "warning"
    ALARM = "alarm"


class ENSOMonitor:
    def __init__(
        self,
        duration_threshold: int = 3,
        el_nino_threshold: float = 0.5,
        la_nina_threshold: float = -0.5,
    ):
        self._duration_threshold = duration_threshold
        self._el_nino_threshold = el_nino_threshold
        self._la_nina_threshold = la_nina_threshold

    def evaluate_enso_state(self, monthly_nino34: list[float]) -> dict:
        values = np.array(monthly_nino34, dtype=np.float64)
        if len(values) < self._duration_threshold:
            return {"level": ENSOState.NEUTRAL, "confidence": 0.0, "nino34_mean": float(values.mean())}

        warm_count = cool_count = max_warm_streak = max_cool_streak = 0
        for v in values:
            if v >= self._el_nino_threshold:
                warm_count += 1
                max_warm_streak = max(max_warm_streak, warm_count)
                cool_count = 0
            elif v <= self._la_nina_threshold:
                cool_count += 1
                max_cool_streak = max(max_cool_streak, cool_count)
                warm_count = 0
            else:
                warm_count = cool_count = 0

        nino34_mean = float(values[-3:].mean()) if len(values) >= 3 else float(values.mean())

        if max_warm_streak >= self._duration_threshold:
            confidence = min(1.0, max_warm_streak / (self._duration_threshold + 2))
            return {"level": ENSOState.EL_NINO, "confidence": confidence, "nino34_mean": nino34_mean}
        elif max_cool_streak >= self._duration_threshold:
            confidence = min(1.0, max_cool_streak / (self._duration_threshold + 2))
            return {"level": ENSOState.LA_NINA, "confidence": confidence, "nino34_mean": nino34_mean}
        else:
            return {"level": ENSOState.NEUTRAL, "confidence": 0.0, "nino34_mean": nino34_mean}

    def compute_soi(self, tahiti_slp: np.ndarray, darwin_slp: np.ndarray) -> np.ndarray:
        diff = tahiti_slp - darwin_slp
        mean_diff = np.mean(diff)
        std_diff = np.std(diff)
        if std_diff == 0:
            return np.zeros_like(diff)
        return 10 * (diff - mean_diff) / std_diff

    def compute_nino_indices(self, sst_data: dict) -> pd.DataFrame:
        from .sst import SSTAnalyzer

        sst = sst_data.get("sst")
        lats = sst_data.get("lats")
        lons = sst_data.get("lons")
        if hasattr(sst, "values"):
            sst = sst.values

        analyzer = SSTAnalyzer()
        regions = {
            "nino12": {"lat_range": (-10, 0), "lon_range": (270, 280)},
            "nino3": {"lat_range": (-5, 5), "lon_range": (210, 270)},
            "nino34": {"lat_range": (-5, 5), "lon_range": (190, 240)},
            "nino4": {"lat_range": (-5, 5), "lon_range": (160, 210)},
        }

        indices = {}
        for name, bounds in regions.items():
            indices[name] = analyzer.extract_region_mean(sst, lats, lons, bounds["lat_range"], bounds["lon_range"])
        return pd.DataFrame([indices])

    def get_alert_level(self, monthly_nino34: list[float], duration_months: int = 3) -> str:
        values = np.array(monthly_nino34, dtype=np.float64)
        if len(values) < duration_months:
            return AlertLevel.NONE

        abs_vals = np.abs(values)
        if np.sum(abs_vals >= 1.0) >= duration_months:
            return AlertLevel.ALARM
        elif np.sum(abs_vals >= 0.8) >= duration_months:
            return AlertLevel.WARNING
        elif np.sum(abs_vals >= 0.5) >= duration_months:
            return AlertLevel.ATTENTION
        return AlertLevel.NONE