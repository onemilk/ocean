import tempfile

import numpy as np
import responses
import xarray as xr

from src.data.sources.ecmwf import ECMWFSource
from src.data.sources.ibtracs import IBTrACSSource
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


@responses.activate
def test_ecmwf_fetch_sst_returns_grid():
    responses.add(
        responses.GET,
        "https://cds.climate.copernicus.eu/api/v2/resources/reanalysis-era5-single-levels?variable=sea_surface_temperature&date=2025-01-01&format=netcdf",
        status=200,
        body=_make_sample_netcdf_bytes(),
    )
    source = ECMWFSource()
    result = source.fetch_sst(date="2025-01-01")
    assert result is not None
    assert "sst" in result


@responses.activate
def test_ecmwf_fails_over_gracefully():
    for _ in range(3):
        responses.add(responses.GET, "https://cds.climate.copernicus.eu/api/v2/resources/reanalysis-era5-single-levels?variable=sea_surface_temperature&date=2025-01-01&format=netcdf", status=503)
    source = ECMWFSource()
    result = source.fetch_sst(date="2025-01-01")
    assert result is None


@responses.activate
def test_ibtracs_fetch_storms_returns_dataframe():
    csv_content = (
        "SID,NAME,NATURE,LAT,LON,ISO_TIME,WMO_WIND,WMO_PRES\n"
        "2025W001S21553,STORM01,TS,12.0,153.0,2025-01-01T00:00:00,35,995\n"
        "2025W001S21553,STORM01,TS,13.5,155.0,2025-01-01T06:00:00,40,990\n"
    )
    responses.add(
        responses.GET,
        "https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/IBTrACS.ALL.list.v04r01.csv",
        status=200,
        body=csv_content,
    )
    source = IBTrACSSource()
    result = source.fetch_storms(year=2025, basin="WP")
    assert result is not None
    assert len(result) == 2
    assert list(result.columns) == ["sid", "name", "nature", "lat", "lon", "time", "wind_kts", "pressure_hpa"]