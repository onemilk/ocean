import numpy as np
import pandas as pd
import pytest
from src.analysis.storm import StormPredictor, StormCategory


def test_categorize_storm():
    predictor = StormPredictor()
    assert predictor.categorize(30) == StormCategory.TD
    assert predictor.categorize(40) == StormCategory.TS
    assert predictor.categorize(70) == StormCategory.C1
    assert predictor.categorize(90) == StormCategory.C2
    assert predictor.categorize(105) == StormCategory.C3
    assert predictor.categorize(120) == StormCategory.C4
    assert predictor.categorize(140) == StormCategory.C5


def test_compute_motion_vector():
    predictor = StormPredictor()
    track = pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=4, freq="6h"),
        "lat": [10.0, 11.0, 12.5, 14.0],
        "lon": [150.0, 149.0, 147.5, 146.0],
    })
    motion = predictor.compute_motion_vector(track)
    assert "speed_kts" in motion
    assert "heading_deg" in motion
    assert motion["speed_kts"] > 0
    assert 270 < motion["heading_deg"] < 360  # NW heading


def test_project_path_linear():
    predictor = StormPredictor()
    track = pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=6, freq="6h"),
        "lat": np.linspace(10, 15, 6),
        "lon": np.linspace(150, 145, 6),
    })
    forecast = predictor.project_path(track, hours_ahead=24)
    assert len(forecast) == 4
    assert forecast["lat"].iloc[-1] > track["lat"].iloc[-1]


def test_compute_cone_of_uncertainty():
    predictor = StormPredictor()
    track = pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=4, freq="6h"),
        "lat": [10, 11, 12, 13],
        "lon": [150, 149, 148, 147],
    })
    cone = predictor.compute_cone_of_uncertainty(track, hours_ahead=24)
    assert "center_lat" in cone
    assert "center_lon" in cone
    assert "radius_km" in cone
    assert len(cone["center_lat"]) >= 3


def test_is_landfall_risk():
    predictor = StormPredictor()
    forecast_points = pd.DataFrame({
        "lat": [12.0, 13.0, 14.0, 14.5],
        "lon": [128.0, 126.0, 124.0, 122.0],
    })
    risk = predictor.assess_landfall_risk(forecast_points)
    assert isinstance(risk["risk_level"], str)
    assert 0 <= risk["probability"] <= 1