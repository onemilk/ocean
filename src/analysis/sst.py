import logging
from typing import Optional

import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)


class SSTAnalyzer:
    def compute_anomaly(
        self, sst: np.ndarray, climatology: np.ndarray
    ) -> np.ndarray:
        """Compute SST anomaly from climatology."""
        return sst - climatology

    def detect_hotspots(
        self, anomaly: np.ndarray, threshold: float = 1.0
    ) -> list[tuple[int, int, float]]:
        """Detect grid cells where anomaly exceeds threshold."""
        hotspots = []
        rows, cols = anomaly.shape
        for i in range(rows):
            for j in range(cols):
                val = anomaly[i, j]
                if abs(val) >= threshold:
                    hotspots.append((i, j, float(val)))
        return sorted(hotspots, key=lambda x: abs(x[2]), reverse=True)

    def compute_temporal_trend(
        self, values: np.ndarray, times: np.ndarray
    ) -> dict:
        """Compute linear trend. Returns slope, intercept, r_squared, p_value."""
        slope, intercept, r_value, p_value, _ = stats.linregress(times, values)
        return {
            "slope": slope,
            "intercept": intercept,
            "r_squared": r_value ** 2,
            "p_value": p_value,
        }

    def extract_region_mean(
        self, sst: np.ndarray, lats: np.ndarray, lons: np.ndarray,
        lat_range: tuple[float, float], lon_range: tuple[float, float],
    ) -> float:
        """Compute area-weighted mean SST over a rectangular region."""
        lat_mask = (lats >= lat_range[0]) & (lats <= lat_range[1])
        lon_mask = (lons >= lon_range[0]) & (lons <= lon_range[1])
        lat_indices = np.where(lat_mask)[0]
        lon_indices = np.where(lon_mask)[0]

        if len(lat_indices) == 0 or len(lon_indices) == 0:
            return float("nan")

        region_sst = sst[np.ix_(lat_indices, lon_indices)]
        weights = np.cos(np.radians(lats[lat_indices]))
        weights_2d = weights[:, np.newaxis] * np.ones(len(lon_indices))
        weighted_mean = np.average(region_sst, weights=weights_2d)
        return float(weighted_mean)

    def compute_climatology(self, sst_grids: list[np.ndarray]) -> np.ndarray:
        """Compute monthly climatology from list of SST grids."""
        if not sst_grids:
            raise ValueError("No grids provided for climatology")
        stack = np.stack(sst_grids, axis=0)
        return np.mean(stack, axis=0)