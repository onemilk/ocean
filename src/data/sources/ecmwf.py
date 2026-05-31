import io
import logging
from typing import Optional

import xarray as xr

from .base import BaseSource

logger = logging.getLogger(__name__)

ECMWF_ERA5_URL = "https://cds.climate.copernicus.eu/api/v2/resources/reanalysis-era5-single-levels"


class ECMWFSource(BaseSource):
    def source_name(self) -> str:
        return "ecmwf_era5"

    def fetch_sst(self, date: str) -> Optional[dict]:
        """Fetch SST from ECMWF ERA5 reanalysis."""
        url = f"{ECMWF_ERA5_URL}?variable=sea_surface_temperature&date={date}&format=netcdf"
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
            logger.error("Failed to parse ECMWF NetCDF: %s", e)
            return None