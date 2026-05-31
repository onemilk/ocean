import io
import logging
from datetime import datetime
from typing import Optional

import xarray as xr

from .base import BaseSource

logger = logging.getLogger(__name__)

NOAA_OISST_BASE = (
    "https://www.ncei.noaa.gov/data/"
    "sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr"
)


class NOAASource(BaseSource):
    def source_name(self) -> str:
        return "noaa_oisst_v2"

    def fetch_sst(self, date: str) -> Optional[dict]:
        """Fetch daily SST from NOAA OISSTv2.

        Returns dict with keys: sst (xr.DataArray), lats, lons, date
        Returns None on failure.
        """
        dt = datetime.strptime(date, "%Y-%m-%d")
        url = f"{NOAA_OISST_BASE}/{dt.strftime('%Y%m')}/oisst-avhrr-v02r01.{dt.strftime('%Y%m%d')}.nc"

        response = self._request_with_retry(url)
        if response is None:
            return None

        try:
            ds = xr.open_dataset(io.BytesIO(response.content), engine="h5netcdf")
            return {
                "sst": ds["sst"].squeeze(),
                "lats": ds["lat"].values,
                "lons": ds["lon"].values,
                "date": date,
            }
        except Exception as e:
            logger.error("Failed to parse NOAA NetCDF: %s", e)
            return None

    def fetch_climatology(self, month: int) -> Optional[dict]:
        """Fetch monthly climatology for a given month (1-12)."""
        url = f"{NOAA_OISST_BASE}/climatology/oisst-v2-clim-{month:02d}.nc"
        response = self._request_with_retry(url)
        if response is None:
            return None
        try:
            ds = xr.open_dataset(io.BytesIO(response.content), engine="h5netcdf")
            return {
                "sst_clim": ds["sst"].squeeze(),
                "lats": ds["lat"].values,
                "lons": ds["lon"].values,
            }
        except Exception as e:
            logger.error("Failed to parse NOAA climatology: %s", e)
            return None