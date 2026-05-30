import numpy as np
import pytest
from src.analysis.sst import SSTAnalyzer


def test_compute_anomaly():
    analyzer = SSTAnalyzer()
    sst = np.array([[28.5, 29.0], [27.8, 26.5]], dtype=np.float64)
    climatology = np.array([[27.0, 28.5], [28.0, 27.0]], dtype=np.float64)
    anomaly = analyzer.compute_anomaly(sst, climatology)
    expected = np.array([[1.5, 0.5], [-0.2, -0.5]])
    np.testing.assert_array_almost_equal(anomaly, expected)


def test_detect_hotspots():
    analyzer = SSTAnalyzer()
    anomaly = np.array([[1.5, 0.3, 0.1], [0.2, 2.1, 0.4], [0.1, 0.0, 1.8]])
    hotspots = analyzer.detect_hotspots(anomaly, threshold=1.0)
    assert len(hotspots) == 3
    assert all(h[2] >= 1.0 for h in hotspots)


def test_compute_temporal_trend():
    analyzer = SSTAnalyzer()
    months = np.arange(30)
    sst_series = 25.0 + 0.02 * months + np.random.default_rng(42).normal(0, 0.3, 30)
    trend = analyzer.compute_temporal_trend(sst_series, months)
    assert trend["slope"] > 0
    assert "r_squared" in trend


def test_extract_nino_region():
    """Extract Niño 3.4 region (5N-5S, 170W-120W) from SST grid"""
    analyzer = SSTAnalyzer()
    lats = np.linspace(-30, 30, 61)  # 1 degree resolution
    lons = np.linspace(120, 280, 161)
    sst = np.random.default_rng(42).normal(27.0, 2.0, (61, 161))
    nino34_mean = analyzer.extract_region_mean(sst, lats, lons, lat_range=(-5, 5), lon_range=(190, 240))
    assert isinstance(nino34_mean, float)
    assert 20 < nino34_mean < 32