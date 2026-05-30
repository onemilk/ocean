import logging
from enum import Enum
from typing import Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class StormCategory(str, Enum):
    TD = "TD"
    TS = "TS"
    C1 = "C1"
    C2 = "C2"
    C3 = "C3"
    C4 = "C4"
    C5 = "C5"


class StormPredictor:
    def categorize(self, wind_kts: float) -> StormCategory:
        if wind_kts < 34:
            return StormCategory.TD
        elif wind_kts < 64:
            return StormCategory.TS
        elif wind_kts < 83:
            return StormCategory.C1
        elif wind_kts < 96:
            return StormCategory.C2
        elif wind_kts < 114:
            return StormCategory.C3
        elif wind_kts < 136:
            return StormCategory.C4
        else:
            return StormCategory.C5

    def compute_motion_vector(self, track: pd.DataFrame) -> dict:
        if len(track) < 2:
            return {"speed_kts": 0.0, "heading_deg": 0.0}
        p1 = track.iloc[-2]
        p2 = track.iloc[-1]
        dt_hours = (p2["time"] - p1["time"]).total_seconds() / 3600
        if dt_hours == 0:
            return {"speed_kts": 0.0, "heading_deg": 0.0}

        dlat = p2["lat"] - p1["lat"]
        dlon = p2["lon"] - p1["lon"]
        lat_mid = np.radians((p1["lat"] + p2["lat"]) / 2)
        dx = dlon * 111.32 * np.cos(lat_mid)
        dy = dlat * 110.574
        dist_km = np.sqrt(dx**2 + dy**2)
        speed_kts = (dist_km / 1.852) / dt_hours
        heading_deg = (np.degrees(np.arctan2(dx, dy)) + 360) % 360
        return {"speed_kts": round(speed_kts, 1), "heading_deg": round(heading_deg, 1)}

    def project_path(self, track: pd.DataFrame, hours_ahead: int = 24, interval_hours: int = 6) -> pd.DataFrame:
        motion = self.compute_motion_vector(track)
        if motion["speed_kts"] < 0.1:
            return track.iloc[-1:].copy()

        last = track.iloc[-1]
        heading_rad = np.radians(motion["heading_deg"])
        speed_deg_per_hour = (motion["speed_kts"] * 1.852) / 111.32

        points = []
        for h in range(interval_hours, hours_ahead + 1, interval_hours):
            dlat = speed_deg_per_hour * h * np.cos(heading_rad) / 110.574 * 111.32
            dlon = speed_deg_per_hour * h * np.sin(heading_rad)
            lat_mid = np.radians(last["lat"] + dlat / 2)
            points.append({
                "time": last["time"] + pd.Timedelta(hours=h),
                "lat": round(last["lat"] + dlat, 2),
                "lon": round(last["lon"] + dlon / np.cos(lat_mid), 2),
            })
        return pd.DataFrame(points)

    def compute_cone_of_uncertainty(self, track: pd.DataFrame, hours_ahead: int = 24) -> dict:
        forecast = self.project_path(track, hours_ahead)
        if forecast.empty:
            return {"center_lat": [], "center_lon": [], "radius_km": []}

        times_ahead = (forecast["time"] - track.iloc[-1]["time"]).dt.total_seconds() / 3600
        radii_km = 60 + 40 * 1.852 * times_ahead / 24
        return {
            "center_lat": forecast["lat"].tolist(),
            "center_lon": forecast["lon"].tolist(),
            "radius_km": radii_km.tolist(),
        }

    def assess_landfall_risk(self, forecast_points: pd.DataFrame) -> dict:
        COASTLINES = {
            "philippines": {"lat": (5, 19), "lon": (117, 127)},
            "vietnam": {"lat": (8, 22), "lon": (102, 110)},
            "japan": {"lat": (30, 45), "lon": (130, 145)},
            "china_east": {"lat": (22, 35), "lon": (110, 123)},
            "australia_ne": {"lat": (-25, -10), "lon": (135, 155)},
            "mexico_west": {"lat": (15, 30), "lon": (245, 260)},
            "us_west": {"lat": (30, 45), "lon": (235, 255)},
        }

        land_points = 0
        total_points = len(forecast_points)
        for _, row in forecast_points.iterrows():
            for bounds in COASTLINES.values():
                if (bounds["lat"][0] <= row["lat"] <= bounds["lat"][1] and
                        bounds["lon"][0] <= row["lon"] <= bounds["lon"][1]):
                    land_points += 1
                    break

        if total_points == 0:
            return {"risk_level": "unknown", "probability": 0.0}

        prob = land_points / total_points
        if prob >= 0.75:
            risk = "high"
        elif prob >= 0.4:
            risk = "moderate"
        elif prob >= 0.1:
            risk = "low"
        else:
            risk = "minimal"
        return {"risk_level": risk, "probability": round(prob, 2)}