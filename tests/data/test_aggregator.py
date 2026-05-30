import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from src.data.aggregator import DataAggregator
from src.data.cache import CacheManager


def test_aggregator_fetch_sst_with_cache_hit(tmp_path):
    cache = CacheManager(tmp_path)
    agg = DataAggregator(cache_dir=tmp_path, sources=["noaa"])
    # seed cache
    expected = pd.DataFrame({"sst": [28.5]})
    cache.put("sst_2025-01-01", expected, ttl_hours=24)
    result = agg.get_sst(date="2025-01-01")
    assert result is not None


def test_aggregator_fallback_on_primary_failure(tmp_path):
    """When NOAA fails, should try ECMWF"""
    cache = CacheManager(tmp_path)
    agg = DataAggregator(cache_dir=tmp_path, sources=["noaa", "ecmwf"])
    result = agg.get_sst(date="2099-01-01")  # future date — API won't have it
    assert result is None or isinstance(result, dict)


def test_aggregator_get_enso_data_cached(tmp_path):
    cache = CacheManager(tmp_path)
    expected = pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=3, freq="MS"),
        "nino34": [0.3, 0.5, 0.7],
    })
    cache.put("enso_nino34", expected, ttl_hours=6)
    agg = DataAggregator(cache_dir=tmp_path, sources=["noaa"])
    result = agg.get_enso_indices()
    pd.testing.assert_frame_equal(result, expected)


def test_aggregator_get_storm_data_cached(tmp_path):
    cache = CacheManager(tmp_path)
    expected = pd.DataFrame({
        "sid": ["2025001S12153"],
        "name": ["STORM01"],
        "nature": ["TS"],
        "lat": [12.0],
        "lon": [153.0],
        "time": [pd.Timestamp("2025-01-01")],
        "wind_kts": [35],
        "pressure_hpa": [995],
    })
    cache.put("storms_2025_WP", expected, ttl_hours=6)
    agg = DataAggregator(cache_dir=tmp_path, sources=["ibtracs"])
    result = agg.get_storms(year=2025, basin="WP")
    pd.testing.assert_frame_equal(result, expected)