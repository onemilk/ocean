import numpy as np
import pandas as pd
import xarray as xr
from src.data.cache import CacheManager


def test_cache_put_and_get_sqlite(tmp_path):
    cache = CacheManager(tmp_path)
    df = pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=3, freq="D"),
        "nino34": [0.3, 0.5, 0.7],
    })
    cache.put("enso_nino34", df)
    result = cache.get("enso_nino34")
    pd.testing.assert_frame_equal(result, df)


def test_cache_put_and_get_netcdf(tmp_path):
    cache = CacheManager(tmp_path)
    da = xr.DataArray(
        np.random.rand(10, 5),
        dims=["lat", "lon"],
        coords={"lat": np.linspace(-30, 30, 10), "lon": np.linspace(120, 280, 5)},
    )
    cache.put("sst_grid", da)
    result = cache.get("sst_grid")
    xr.testing.assert_allclose(result, da)


def test_cache_ttl_expired_returns_none(tmp_path):
    cache = CacheManager(tmp_path)
    df = pd.DataFrame({"value": [1.0]})
    cache.put("test_key", df, ttl_hours=0)  # immediate expiry
    result = cache.get("test_key")
    assert result is None


def test_cache_cleanup_removes_expired(tmp_path):
    cache = CacheManager(tmp_path)
    df = pd.DataFrame({"value": [1.0]})
    cache.put("fresh", df, ttl_hours=24)
    cache.put("stale", df, ttl_hours=-1)
    removed = cache.cleanup()
    assert removed >= 1
    assert cache.get("fresh") is not None
    assert cache.get("stale") is None


def test_cache_estimate_disk_usage(tmp_path):
    cache = CacheManager(tmp_path)
    da = xr.DataArray(np.zeros((100, 50)), dims=["lat", "lon"])
    cache.put("large_grid", da)
    usage_mb = cache.disk_usage_mb()
    assert usage_mb > 0