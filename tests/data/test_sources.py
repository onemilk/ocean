import tempfile

import numpy as np
import responses
import xarray as xr

from src.data.sources.noaa import NOAASource


def _make_sample_netcdf_bytes():
    """Create minimal NetCDF bytes for testing"""
    da = xr.DataArray(
        np.random.rand(20, 10).astype(np.float32),
        dims=["lat", "lon"],
        coords={
            "lat": np.linspace(-30, 30, 20),
            "lon": np.linspace(120, 280, 10),
        },
        name="sst",
    )
    with tempfile.NamedTemporaryFile(suffix=".nc", delete=False) as tmp:
        tmp_path = tmp.name
    da.to_netcdf(tmp_path)
    with open(tmp_path, "rb") as f:
        data = f.read()
    import os
    os.unlink(tmp_path)
    return data


@responses.activate
def test_noaa_fetch_sst_returns_grid():
    responses.add(
        responses.GET,
        "https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/202501/oisst-avhrr-v02r01.20250101.nc",
        status=200,
        body=_make_sample_netcdf_bytes(),
        content_type="application/octet-stream",
    )

    source = NOAASource()
    result = source.fetch_sst(date="2025-01-01")

    assert result is not None
    assert "sst" in result
    assert result["sst"].shape == (20, 10)


@responses.activate
def test_noaa_fetch_sst_retries_on_failure():
    responses.add(
        responses.GET,
        "https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/202501/oisst-avhrr-v02r01.20250101.nc",
        status=500,
    )
    responses.add(
        responses.GET,
        "https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/202501/oisst-avhrr-v02r01.20250101.nc",
        status=200,
        body=_make_sample_netcdf_bytes(),
    )

    source = NOAASource()
    result = source.fetch_sst(date="2025-01-01")
    assert result is not None
    assert len(responses.calls) == 2


@responses.activate
def test_noaa_fetch_sst_returns_none_after_all_retries():
    for _ in range(3):
        responses.add(
            responses.GET,
            "https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/202501/oisst-avhrr-v02r01.20250101.nc",
            status=503,
        )

    source = NOAASource()
    result = source.fetch_sst(date="2025-01-01")
    assert result is None