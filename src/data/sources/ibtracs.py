import io
import logging
from datetime import datetime
from typing import Optional

import pandas as pd

from .base import BaseSource

logger = logging.getLogger(__name__)

IBTRACS_URL = (
    "https://www.ncei.noaa.gov/data/"
    "international-best-track-archive-for-climate-stewardship-ibtracs/"
    "v04r01/access/csv/IBTrACS.ALL.list.v04r01.csv"
)

BASIN_CODES = {
    "WP": "W",
    "EP": "E",
    "SP": "S",
    "NI": "B",
}


class IBTrACSSource(BaseSource):
    def source_name(self) -> str:
        return "ibtracs_v4"

    def fetch_storms(self, year: int, basin: str = "WP") -> Optional[pd.DataFrame]:
        """Fetch storm tracks for a given year and basin."""
        url = IBTRACS_URL
        response = self._request_with_retry(url)
        if response is None:
            return None

        try:
            df = pd.read_csv(
                io.StringIO(response.text),
                usecols=["SID", "NAME", "NATURE", "LAT", "LON", "ISO_TIME", "WMO_WIND", "WMO_PRES"],
                dtype={"SID": str, "NAME": str, "NATURE": str},
            )
        except Exception as e:
            logger.error("Failed to parse IBTrACS CSV: %s", e)
            return None

        basin_code = BASIN_CODES.get(basin, "W")
        df = df[df["SID"].str[4] == basin_code].copy()
        df["ISO_TIME"] = pd.to_datetime(df["ISO_TIME"], errors="coerce")
        df = df[df["ISO_TIME"].dt.year == year]
        df = df.dropna(subset=["LAT", "LON"])

        return pd.DataFrame({
            "sid": df["SID"],
            "name": df["NAME"],
            "nature": df["NATURE"].str.strip(),
            "lat": df["LAT"].astype(float),
            "lon": df["LON"].astype(float),
            "time": df["ISO_TIME"],
            "wind_kts": pd.to_numeric(df["WMO_WIND"], errors="coerce").fillna(0).astype(int),
            "pressure_hpa": pd.to_numeric(df["WMO_PRES"], errors="coerce").fillna(1013).astype(int),
        })