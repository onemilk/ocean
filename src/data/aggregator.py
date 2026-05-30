import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

from .cache import CacheManager
from .sources.noaa import NOAASource
from .sources.ecmwf import ECMWFSource
from .sources.ibtracs import IBTrACSSource

logger = logging.getLogger(__name__)

SOURCE_MAP = {
    "noaa": NOAASource,
    "ecmwf": ECMWFSource,
    "ibtracs": IBTrACSSource,
}


class DataAggregator:
    def __init__(
        self,
        cache_dir: Path,
        sources: Optional[list[str]] = None,
    ):
        self._cache = CacheManager(cache_dir)
        self._sources = sources or ["noaa", "ecmwf", "ibtracs"]
        self._adapters = {}
        for name in self._sources:
            if name in SOURCE_MAP:
                self._adapters[name] = SOURCE_MAP[name]()

    def get_sst(self, date: str) -> Optional[dict]:
        cache_key = f"sst_{date}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached if isinstance(cached, dict) else {"sst": cached}

        order = [s for s in ["noaa", "ecmwf"] if s in self._adapters]
        for source_name in order:
            adapter = self._adapters[source_name]
            result = adapter.fetch_sst(date)
            if result is not None:
                self._cache.put(cache_key, result, ttl_hours=24)
                return result
            logger.info("Source %s failed for %s, trying fallback", source_name, date)

        logger.warning("All sources failed for SST on %s", date)
        return None

    def get_enso_indices(self) -> Optional[pd.DataFrame]:
        """Return cached Nino indices. Computation is done by ENSOMonitor."""
        cache_key = "enso_nino34"
        return self._cache.get(cache_key)

    def get_storms(self, year: int, basin: str = "WP") -> Optional[pd.DataFrame]:
        cache_key = f"storms_{year}_{basin}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        if "ibtracs" in self._adapters:
            result = self._adapters["ibtracs"].fetch_storms(year, basin)
            if result is not None:
                self._cache.put(cache_key, result, ttl_hours=6)
                return result

        return None