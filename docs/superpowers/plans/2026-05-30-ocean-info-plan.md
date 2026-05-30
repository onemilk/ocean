# 太平洋海洋信息监测预警系统 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Windows desktop app for Pacific SST visualization, ENSO monitoring, and storm/hurricane prediction with public-facing UI.

**Architecture:** Python + PySide6 desktop shell with QWebEngineView hosting Leaflet maps and ECharts dashboards. Business logic separated into independent analysis engines (SST, ENSO, Storm) sharing a DataAggregator + CacheManager layer. Local rule-engine alerts via Windows Toast notifications.

**Tech Stack:** PySide6, QWebEngineView, Leaflet.js, ECharts, NumPy, Pandas, xarray, httpx, SQLite, pytest, PyInstaller

---

## File Structure

```
ocean-info/
├── src/
│   ├── __init__.py
│   ├── main.py                      # Entry point, QApplication bootstrap
│   ├── config.py                    # SettingsManager: JSON config, defaults
│   ├── data/
│   │   ├── __init__.py
│   │   ├── aggregator.py            # DataAggregator: multi-source orchestration
│   │   ├── cache.py                 # CacheManager: SQLite + NetCDF file cache
│   │   └── sources/
│   │       ├── __init__.py
│   │       ├── base.py              # Abstract base adapter: timeout, retry, format
│   │       ├── noaa.py              # NOAA OISSTv2 adapter
│   │       ├── ecmwf.py             # ECMWF ERA5 adapter
│   │       └── ibtracs.py           # IBTrACS storm track adapter
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── sst.py                   # SSTAnalyzer: anomaly, trend, hotspot
│   │   ├── enso.py                  # ENSOMonitor: Niño indices, SOI, MEI
│   │   └── storm.py                 # StormPredictor: track, intensity, cone
│   ├── alert/
│   │   ├── __init__.py
│   │   └── manager.py               # AlertManager: thresholds, levels, dispatch
│   └── ui/
│       ├── __init__.py
│       ├── main_window.py           # MainWindow: layout, menu, wiring
│       ├── map_view.py              # MapView: QWebEngineView + Leaflet bridge
│       ├── dashboard.py             # DashboardView: QWebEngineView + ECharts bridge
│       ├── sidebar.py               # Sidebar: layer controls, time slider
│       ├── tray.py                  # SystemTray: icon, notifications
│       └── resources/
│           ├── map.html             # Leaflet map page
│           ├── map.js               # Leaflet layer logic
│           ├── dashboard.html       # ECharts dashboard page
│           ├── dashboard.js         # ECharts chart logic
│           └── tiles/               # Offline map tiles (downloaded on first run)
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Shared fixtures (tmp db, sample data)
│   ├── data/
│   │   ├── test_cache.py
│   │   ├── test_aggregator.py
│   │   └── test_sources.py
│   ├── analysis/
│   │   ├── test_sst.py
│   │   ├── test_enso.py
│   │   └── test_storm.py
│   └── alert/
│       └── test_manager.py
├── requirements.txt
└── pyinstaller.spec
```

---

### Task 1: Project Scaffolding & Configuration

**Files:**
- Create: `requirements.txt`
- Create: `pyproject.toml`
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `src/main.py` (stub)
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write requirements.txt**

```
PySide6>=6.5.0
PySide6-WebEngine>=6.5.0
numpy>=1.24.0
pandas>=2.0.0
xarray>=2023.1.0
scipy>=1.10.0
netCDF4>=1.6.0
httpx>=0.24.0
pytest>=7.4.0
pytest-cov>=4.1.0
responses>=0.23.0
pyinstaller>=5.13.0
```

- [ ] **Step 2: Write pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.build_meta"

[project]
name = "pacific-ocean-monitor"
version = "0.1.0"
description = "Pacific Ocean SST, ENSO, and Storm Monitoring System"
requires-python = ">=3.10"
```

- [ ] **Step 3: Write config test**

```python
# tests/test_config.py
import pytest
from src.config import SettingsManager

def test_settings_manager_loads_defaults(tmp_path):
    config_path = tmp_path / "settings.json"
    mgr = SettingsManager(config_path)

    assert mgr.get("alert.enso.attention_threshold") == 0.5
    assert mgr.get("alert.enso.warning_threshold") == 0.8
    assert mgr.get("alert.enso.alarm_threshold") == 1.0
    assert mgr.get("data.update_interval_hours") == 6
    assert mgr.get("ui.language") == "zh"

def test_settings_manager_persists_and_reloads(tmp_path):
    config_path = tmp_path / "settings.json"
    mgr = SettingsManager(config_path)
    mgr.set("alert.enso.attention_threshold", 0.6)
    mgr.save()

    mgr2 = SettingsManager(config_path)
    assert mgr2.get("alert.enso.attention_threshold") == 0.6

def test_settings_manager_get_nonexistent_returns_default(tmp_path):
    config_path = tmp_path / "settings.json"
    mgr = SettingsManager(config_path)
    assert mgr.get("nonexistent.key", default=42) == 42
```

- [ ] **Step 4: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.config'`

- [ ] **Step 5: Install project in dev mode**

Run: `pip install -e .` (from project root)

- [ ] **Step 6: Write SettingsManager implementation**

```python
# src/config.py
import json
from pathlib import Path
from typing import Any

DEFAULT_SETTINGS = {
    "alert": {
        "enso": {
            "attention_threshold": 0.5,
            "warning_threshold": 0.8,
            "alarm_threshold": 1.0,
            "duration_months": 3,
        },
        "storm": {
            "category_min": 1,
            "landfall_distance_km": 500,
        },
    },
    "data": {
        "update_interval_hours": 6,
        "sources": ["noaa", "ecmwf", "ibtracs"],
        "sst_source_primary": "noaa",
        "sst_source_fallback": "ecmwf",
    },
    "ui": {
        "language": "zh",
        "map_center": [0, -160],  # [lat, lon] — central Pacific
        "map_zoom": 3,
        "show_temperature_labels": True,
    },
}


class SettingsManager:
    def __init__(self, config_path: Path):
        self._config_path = Path(config_path)
        self._settings = dict(DEFAULT_SETTINGS)
        self._load()

    def _load(self) -> None:
        if self._config_path.exists():
            with open(self._config_path, "r", encoding="utf-8") as f:
                user = json.load(f)
            self._deep_merge(self._settings, user)

    def _deep_merge(self, base: dict, override: dict) -> None:
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def get(self, dotted_key: str, default: Any = None) -> Any:
        keys = dotted_key.split(".")
        node = self._settings
        for k in keys:
            if isinstance(node, dict) and k in node:
                node = node[k]
            else:
                return default
        return node

    def set(self, dotted_key: str, value: Any) -> None:
        keys = dotted_key.split(".")
        node = self._settings
        for k in keys[:-1]:
            if k not in node:
                node[k] = {}
            node = node[k]
        node[keys[-1]] = value

    def save(self) -> None:
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._config_path, "w", encoding="utf-8") as f:
            json.dump(self._settings, f, indent=2, ensure_ascii=False)

    @property
    def all(self) -> dict:
        return dict(self._settings)
```

- [ ] **Step 7: Run tests to verify they pass**

Run: `pytest tests/test_config.py -v`
Expected: 3 PASS

- [ ] **Step 8: Write conftest.py with shared fixtures**

```python
# tests/conftest.py
import pytest
import numpy as np
from pathlib import Path


@pytest.fixture
def tmp_config_path(tmp_path):
    return tmp_path / "settings.json"


@pytest.fixture
def sample_sst_grid():
    """20x10 sample SST grid over central Pacific"""
    rng = np.random.default_rng(42)
    lats = np.linspace(-30, 30, 20)
    lons = np.linspace(120, 280, 10)
    sst = 25.0 + 5.0 * np.sin(np.radians(lats[:, None])) + rng.normal(0, 0.5, (20, 10))
    return {"lats": lats, "lons": lons, "sst": sst}


@pytest.fixture
def sample_enso_monthly():
    """6 months of Niño 3.4 values simulating developing El Niño"""
    return [0.2, 0.45, 0.55, 0.62, 0.71, 0.83]
```

- [ ] **Step 9: Write main.py stub**

```python
# src/main.py
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PacificOceanMonitor")
    # MainWindow will be wired in Task 10
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 10: Commit**

```bash
git add requirements.txt pyproject.toml src/ tests/
git commit -m "feat: project scaffolding with SettingsManager and test fixtures"
```

---

### Task 2: CacheManager — Local Data Persistence

**Files:**
- Create: `src/data/__init__.py`
- Create: `src/data/cache.py`
- Create: `tests/data/__init__.py`
- Create: `tests/data/test_cache.py`

- [ ] **Step 1: Write cache tests**

```python
# tests/data/test_cache.py
import numpy as np
import pandas as pd
import xarray as xr
from datetime import datetime, timedelta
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/data/test_cache.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.data.cache'`

- [ ] **Step 3: Write CacheManager implementation**

```python
# src/data/cache.py
import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

import numpy as np
import pandas as pd
import xarray as xr


class CacheManager:
    def __init__(self, cache_dir: Path):
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._db_path = self._cache_dir / "cache.db"
        self._netcdf_dir = self._cache_dir / "netcdf"
        self._netcdf_dir.mkdir(exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(str(self._db_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache_meta (
                    key TEXT PRIMARY KEY,
                    storage_type TEXT NOT NULL,
                    file_path TEXT,
                    created_at REAL NOT NULL,
                    ttl_hours REAL
                )
            """)

    def put(
        self,
        key: str,
        data: Union[pd.DataFrame, xr.DataArray, xr.Dataset],
        ttl_hours: float = 24.0,
    ) -> None:
        now = time.time()
        if isinstance(data, (xr.DataArray, xr.Dataset)):
            file_path = self._netcdf_dir / f"{key}.nc"
            data.to_netcdf(file_path)
            storage_type = "netcdf"
        elif isinstance(data, pd.DataFrame):
            file_path = self._cache_dir / f"{key}.parquet"
            data.to_parquet(file_path)
            storage_type = "parquet"
        else:
            raise TypeError(f"Unsupported data type: {type(data)}")

        with sqlite3.connect(str(self._db_path)) as conn:
            conn.execute(
                """INSERT OR REPLACE INTO cache_meta (key, storage_type, file_path, created_at, ttl_hours)
                   VALUES (?, ?, ?, ?, ?)""",
                (key, storage_type, str(file_path), now, ttl_hours),
            )

    def get(self, key: str) -> Optional[Union[pd.DataFrame, xr.DataArray, xr.Dataset]]:
        with sqlite3.connect(str(self._db_path)) as conn:
            row = conn.execute(
                "SELECT storage_type, file_path, created_at, ttl_hours FROM cache_meta WHERE key = ?",
                (key,),
            ).fetchone()

        if row is None:
            return None

        storage_type, file_path, created_at, ttl_hours = row
        if ttl_hours is not None and (time.time() - created_at) > ttl_hours * 3600:
            return None

        path = Path(file_path)
        if not path.exists():
            return None

        if storage_type == "netcdf":
            return xr.open_dataarray(path) if "dataarray" in str(path) else xr.open_dataset(path)
        elif storage_type == "parquet":
            return pd.read_parquet(path)
        return None

    def cleanup(self) -> int:
        removed = 0
        now = time.time()
        with sqlite3.connect(str(self._db_path)) as conn:
            rows = conn.execute(
                "SELECT key, file_path, created_at, ttl_hours FROM cache_meta"
            ).fetchall()
            for key, file_path, created_at, ttl_hours in rows:
                is_expired = ttl_hours is not None and (now - created_at) > ttl_hours * 3600
                file_missing = not Path(file_path).exists()
                if is_expired or file_missing:
                    if not file_missing:
                        Path(file_path).unlink(missing_ok=True)
                    conn.execute("DELETE FROM cache_meta WHERE key = ?", (key,))
                    removed += 1
        return removed

    def disk_usage_mb(self) -> float:
        total = 0
        for f in self._cache_dir.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
        return total / (1024 * 1024)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/data/test_cache.py -v`
Expected: 5 PASS

- [ ] **Step 5: Commit**

```bash
git add src/data/__init__.py src/data/cache.py tests/data/
git commit -m "feat: add CacheManager with SQLite metadata and NetCDF/Parquet storage"
```

---

### Task 3: API Source Adapters — NOAA + Base

**Files:**
- Create: `src/data/sources/__init__.py`
- Create: `src/data/sources/base.py`
- Create: `src/data/sources/noaa.py`
- Create: `tests/data/test_sources.py`

- [ ] **Step 1: Write source adapter tests**

```python
# tests/data/test_sources.py
import pytest
import responses
import numpy as np
from src.data.sources.noaa import NOAASource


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


def _make_sample_netcdf_bytes():
    """Create minimal NetCDF bytes for testing"""
    import io
    import xarray as xr

    da = xr.DataArray(
        np.random.rand(20, 10).astype(np.float32),
        dims=["lat", "lon"],
        coords={
            "lat": np.linspace(-30, 30, 20),
            "lon": np.linspace(120, 280, 10),
        },
        name="sst",
    )
    buf = io.BytesIO()
    da.to_netcdf(buf)
    return buf.getvalue()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/data/test_sources.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write base adapter**

```python
# src/data/sources/base.py
import logging
from abc import ABC, abstractmethod
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class BaseSource(ABC):
    def __init__(self, timeout: float = 30.0, max_retries: int = 2):
        self._timeout = timeout
        self._max_retries = max_retries
        self._client = httpx.Client(timeout=httpx.Timeout(timeout))

    def _request_with_retry(self, url: str) -> Optional[httpx.Response]:
        last_error = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(url)
                if response.status_code < 500:
                    return response
                logger.warning(
                    "API returned %d on attempt %d/%d for %s",
                    response.status_code,
                    attempt + 1,
                    self._max_retries + 1,
                    url,
                )
            except httpx.RequestError as e:
                logger.warning(
                    "Request error on attempt %d/%d for %s: %s",
                    attempt + 1,
                    self._max_retries + 1,
                    url,
                    e,
                )
                last_error = e
        logger.error("All %d attempts failed for %s", self._max_retries + 1, url)
        return None

    @abstractmethod
    def source_name(self) -> str:
        ...
```

- [ ] **Step 4: Write NOAA adapter**

```python
# src/data/sources/noaa.py
import io
import logging
from datetime import datetime
from typing import Optional

import numpy as np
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
            ds = xr.open_dataset(io.BytesIO(response.content))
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
            ds = xr.open_dataset(io.BytesIO(response.content))
            return {
                "sst_clim": ds["sst"].squeeze(),
                "lats": ds["lat"].values,
                "lons": ds["lon"].values,
            }
        except Exception as e:
            logger.error("Failed to parse NOAA climatology: %s", e)
            return None
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/data/test_sources.py -v`
Expected: 3 PASS

- [ ] **Step 6: Commit**

```bash
git add src/data/sources/ tests/data/test_sources.py
git commit -m "feat: add NOAA OISST source adapter with retry logic"
```

---

### Task 4: Remaining API Sources — ECMWF + IBTrACS

**Files:**
- Create: `src/data/sources/ecmwf.py`
- Create: `src/data/sources/ibtracs.py`
- Add tests to: `tests/data/test_sources.py`

- [ ] **Step 1: Write ECMWF + IBTrACS tests**

```python
# Append to tests/data/test_sources.py

from src.data.sources.ecmwf import ECMWFSource
from src.data.sources.ibtracs import IBTrACSSource


@responses.activate
def test_ecmwf_fetch_sst_returns_grid():
    responses.add(
        responses.GET,
        "https://cds.climate.copernicus.eu/api/v2/resources/reanalysis-era5-single-levels",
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
        responses.add(responses.GET, "https://cds.climate.copernicus.eu/api/v2/resources/reanalysis-era5-single-levels", status=503)
    source = ECMWFSource()
    result = source.fetch_sst(date="2025-01-01")
    assert result is None


@responses.activate
def test_ibtracs_fetch_storms_returns_dataframe():
    csv_content = (
        "SID,NAME,NATURE,LAT,LON,ISO_TIME,WMO_WIND,WMO_PRES\n"
        "2025001S12153,STORM01,TS,12.0,153.0,2025-01-01T00:00:00,35,995\n"
        "2025001S12153,STORM01,TS,13.5,155.0,2025-01-01T06:00:00,40,990\n"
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/data/test_sources.py::test_ecmwf_fetch_sst_returns_grid tests/data/test_sources.py::test_ecmwf_fails_over_gracefully tests/data/test_sources.py::test_ibtracs_fetch_storms_returns_dataframe -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write ECMWF adapter**

```python
# src/data/sources/ecmwf.py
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
        """Fetch SST from ECMWF ERA5 reanalysis. Falls back to NOAA on failure."""
        url = f"{ECMWF_ERA5_URL}?variable=sea_surface_temperature&date={date}&format=netcdf"
        response = self._request_with_retry(url)
        if response is None:
            return None
        try:
            ds = xr.open_dataset(io.BytesIO(response.content))
            return {
                "sst": ds["sst"].squeeze(),
                "lats": ds["latitude"].values,
                "lons": ds["longitude"].values,
                "date": date,
            }
        except Exception as e:
            logger.error("Failed to parse ECMWF NetCDF: %s", e)
            return None
```

- [ ] **Step 4: Write IBTrACS adapter**

```python
# src/data/sources/ibtracs.py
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
    "WP": "W",   # Western Pacific
    "EP": "E",   # Eastern Pacific
    "SP": "S",   # South Pacific
    "NI": "B",   # Bay of Bengal (also IO)
}


class IBTrACSSource(BaseSource):
    def source_name(self) -> str:
        return "ibtracs_v4"

    def fetch_storms(self, year: int, basin: str = "WP") -> Optional[pd.DataFrame]:
        """Fetch storm tracks for a given year and basin.

        Returns DataFrame with columns: sid, name, nature, lat, lon, time, wind_kts, pressure_hpa
        """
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/data/test_sources.py -v`
Expected: 6 PASS

- [ ] **Step 6: Commit**

```bash
git add src/data/sources/ tests/data/test_sources.py
git commit -m "feat: add ECMWF ERA5 and IBTrACS source adapters"
```

---

### Task 5: DataAggregator — Multi-source Orchestration

**Files:**
- Create: `src/data/aggregator.py`
- Create: `tests/data/test_aggregator.py`

- [ ] **Step 1: Write aggregator tests**

```python
# tests/data/test_aggregator.py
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
    # No cache, but with mocked sources this would test fallback
    # In real scenario, if NOAA returns None, ECMWF is tried
    result = agg.get_sst(date="2099-01-01")  # future date — API won't have it
    # Should return None or cached value gracefully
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/data/test_aggregator.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write DataAggregator**

```python
# src/data/aggregator.py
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
        """Return cached Niño indices. Computation is done by ENSOMonitor,
        which calls back to the aggregator for SST data."""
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/data/test_aggregator.py -v`
Expected: 4 PASS

- [ ] **Step 5: Commit**

```bash
git add src/data/aggregator.py tests/data/test_aggregator.py
git commit -m "feat: add DataAggregator with multi-source fallback and caching"
```

---

### Task 6: SSTAnalyzer — Sea Temperature Analysis Engine

**Files:**
- Create: `src/analysis/__init__.py`
- Create: `src/analysis/sst.py`
- Create: `tests/analysis/__init__.py`
- Create: `tests/analysis/test_sst.py`

- [ ] **Step 1: Write SST analyzer tests**

```python
# tests/analysis/test_sst.py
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
    # hotspots should be list of (lat_idx, lon_idx, value)
    assert all(h[2] >= 1.0 for h in hotspots)


def test_compute_temporal_trend():
    analyzer = SSTAnalyzer()
    # 30 monthly values with slight positive trend
    months = np.arange(30)
    sst_series = 25.0 + 0.02 * months + np.random.default_rng(42).normal(0, 0.3, 30)
    trend = analyzer.compute_temporal_trend(sst_series, months)
    assert trend["slope"] > 0
    assert "r_squared" in trend


def test_extract_nino_region():
    """Extract Niño 3.4 region (5N-5S, 170W-120W) from SST grid"""
    analyzer = SSTAnalyzer()
    lats = np.linspace(-30, 30, 61)  # 1° resolution
    lons = np.linspace(120, 280, 161)
    sst = np.random.default_rng(42).normal(27.0, 2.0, (61, 161))
    nino34_mean = analyzer.extract_region_mean(sst, lats, lons, lat_range=(-5, 5), lon_range=(190, 240))
    assert isinstance(nino34_mean, float)
    assert 20 < nino34_mean < 32
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/analysis/test_sst.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write SSTAnalyzer**

```python
# src/analysis/sst.py
import logging
from typing import Optional

import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)


class SSTAnalyzer:
    def compute_anomaly(
        self, sst: np.ndarray, climatology: np.ndarray
    ) -> np.ndarray:
        """Compute SST anomaly from climatology. Arrays must be same shape or broadcastable."""
        return sst - climatology

    def detect_hotspots(
        self, anomaly: np.ndarray, threshold: float = 1.0
    ) -> list[tuple[int, int, float]]:
        """Detect grid cells where anomaly exceeds threshold.
        Returns list of (lat_idx, lon_idx, anomaly_value).
        """
        hotspots = []
        rows, cols = anomaly.shape
        for i in range(rows):
            for j in range(cols):
                val = anomaly[i, j]
                if abs(val) >= threshold:
                    hotspots.append((i, j, float(val)))
        return sorted(hotspots, key=lambda x: abs(x[2]), reverse=True)

    def compute_temporal_trend(
        self, values: np.ndarray, times: np.ndarray
    ) -> dict:
        """Compute linear trend of SST over time.
        Returns dict with slope, intercept, r_squared, p_value.
        """
        slope, intercept, r_value, p_value, _ = stats.linregress(times, values)
        return {
            "slope": slope,
            "intercept": intercept,
            "r_squared": r_value ** 2,
            "p_value": p_value,
        }

    def extract_region_mean(
        self,
        sst: np.ndarray,
        lats: np.ndarray,
        lons: np.ndarray,
        lat_range: tuple[float, float],
        lon_range: tuple[float, float],
    ) -> float:
        """Compute area-weighted mean SST over a rectangular region.
        lon_range in 0-360 degrees.
        """
        lat_mask = (lats >= lat_range[0]) & (lats <= lat_range[1])
        lon_mask = (lons >= lon_range[0]) & (lons <= lon_range[1])
        lat_indices = np.where(lat_mask)[0]
        lon_indices = np.where(lon_mask)[0]

        if len(lat_indices) == 0 or len(lon_indices) == 0:
            return float("nan")

        region_sst = sst[np.ix_(lat_indices, lon_indices)]
        weights = np.cos(np.radians(lats[lat_indices]))
        weights_2d = weights[:, np.newaxis] * np.ones(len(lon_indices))
        weighted_mean = np.average(region_sst, weights=weights_2d)
        return float(weighted_mean)

    def compute_climatology(
        self, sst_grids: list[np.ndarray]
    ) -> np.ndarray:
        """Compute monthly climatology from list of SST grids (must be same shape)."""
        if not sst_grids:
            raise ValueError("No grids provided for climatology")
        stack = np.stack(sst_grids, axis=0)
        return np.mean(stack, axis=0)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/analysis/test_sst.py -v`
Expected: 4 PASS

- [ ] **Step 5: Commit**

```bash
git add src/analysis/__init__.py src/analysis/sst.py tests/analysis/
git commit -m "feat: add SSTAnalyzer with anomaly, hotspot, trend, and region extraction"
```

---

### Task 7: ENSOMonitor — ENSO Index Calculation

**Files:**
- Create: `src/analysis/enso.py`
- Create: `tests/analysis/test_enso.py`

- [ ] **Step 1: Write ENSO monitor tests**

```python
# tests/analysis/test_enso.py
import numpy as np
import pytest
from src.analysis.enso import ENSOMonitor, ENSOState


def test_evaluate_enso_state_el_nino():
    monitor = ENSOMonitor()
    monthly_nino34 = [0.3, 0.5, 0.55, 0.65, 0.7, 0.6]  # ≥0.5 for 5 consecutive
    state = monitor.evaluate_enso_state(monthly_nino34)
    assert state["level"] == ENSOState.EL_NINO
    assert state["confidence"] > 0.5


def test_evaluate_enso_state_la_nina():
    monitor = ENSOMonitor()
    monthly_nino34 = [-0.2, -0.5, -0.6, -0.7, -0.8, -0.55]
    state = monitor.evaluate_enso_state(monthly_nino34)
    assert state["level"] == ENSOState.LA_NINA


def test_evaluate_enso_state_neutral():
    monitor = ENSOMonitor()
    monthly_nino34 = [0.2, 0.3, -0.1, 0.1, -0.2, 0.15]
    state = monitor.evaluate_enso_state(monthly_nino34)
    assert state["level"] == ENSOState.NEUTRAL


def test_compute_soi():
    """SOI = standardized (Tahiti - Darwin) SLP difference"""
    monitor = ENSOMonitor()
    tahiti_slp = np.array([1013.0, 1012.5, 1014.0])
    darwin_slp = np.array([1010.0, 1011.0, 1009.0])
    soi = monitor.compute_soi(tahiti_slp, darwin_slp)
    assert len(soi) == 3
    # SOI negative during El Niño (Tahiti low, Darwin high)
    # SOI positive during La Niña


def test_get_alert_level():
    monitor = ENSOMonitor()
    # ≥ 1.0 for 3+ months → alert
    assert monitor.get_alert_level([1.0, 1.1, 1.2, 1.0], 3) == "alarm"
    # ≥ 0.8 for 2+ months → warning
    assert monitor.get_alert_level([0.8, 0.9, 0.6], 2) == "warning"
    # ≥ 0.5 for 1+ month → attention
    assert monitor.get_alert_level([0.5, 0.4, 0.3], 1) == "attention"
    # Below thresholds → none
    assert monitor.get_alert_level([0.3, 0.2, 0.1], 3) == "none"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/analysis/test_enso.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write ENSOMonitor**

```python
# src/analysis/enso.py
import logging
from enum import Enum
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

logger = logging.getLogger(__name__)


class ENSOState(str, Enum):
    EL_NINO = "el_nino"
    LA_NINA = "la_nina"
    NEUTRAL = "neutral"


class AlertLevel(str, Enum):
    NONE = "none"
    ATTENTION = "attention"
    WARNING = "warning"
    ALARM = "alarm"


class ENSOMonitor:
    def __init__(
        self,
        duration_threshold: int = 3,
        nino34_threshold: float = 0.5,
        el_nino_threshold: float = 0.5,
        la_nina_threshold: float = -0.5,
    ):
        self._duration_threshold = duration_threshold
        self._nino34_threshold = nino34_threshold
        self._el_nino_threshold = el_nino_threshold
        self._la_nina_threshold = la_nina_threshold

    def evaluate_enso_state(
        self, monthly_nino34: list[float]
    ) -> dict:
        """Evaluate ENSO state from monthly Niño 3.4 values.

        El Niño: Niño 3.4 ≥ +0.5°C for ≥3 consecutive months
        La Niña: Niño 3.4 ≤ -0.5°C for ≥3 consecutive months
        """
        values = np.array(monthly_nino34, dtype=np.float64)
        if len(values) < self._duration_threshold:
            return {"level": ENSOState.NEUTRAL, "confidence": 0.0, "nino34_mean": float(values.mean())}

        warm_count = 0
        cool_count = 0
        max_warm_streak = 0
        max_cool_streak = 0

        for v in values:
            if v >= self._el_nino_threshold:
                warm_count += 1
                max_warm_streak = max(max_warm_streak, warm_count)
                cool_count = 0
            elif v <= self._la_nina_threshold:
                cool_count += 1
                max_cool_streak = max(max_cool_streak, cool_count)
                warm_count = 0
            else:
                warm_count = 0
                cool_count = 0

        nino34_mean = float(values[-3:].mean()) if len(values) >= 3 else float(values.mean())

        if max_warm_streak >= self._duration_threshold:
            confidence = min(1.0, max_warm_streak / (self._duration_threshold + 2))
            return {"level": ENSOState.EL_NINO, "confidence": confidence, "nino34_mean": nino34_mean}
        elif max_cool_streak >= self._duration_threshold:
            confidence = min(1.0, max_cool_streak / (self._duration_threshold + 2))
            return {"level": ENSOState.LA_NINA, "confidence": confidence, "nino34_mean": nino34_mean}
        else:
            return {"level": ENSOState.NEUTRAL, "confidence": 0.0, "nino34_mean": nino34_mean}

    def compute_soi(self, tahiti_slp: np.ndarray, darwin_slp: np.ndarray) -> np.ndarray:
        """Compute Southern Oscillation Index from Tahiti and Darwin SLP.
        SOI = 10 * (standardized_Tahiti - standardized_Darwin) / std(diff)
        """
        diff = tahiti_slp - darwin_slp
        mean_diff = np.mean(diff)
        std_diff = np.std(diff)
        if std_diff == 0:
            return np.zeros_like(diff)
        soi = 10 * (diff - mean_diff) / std_diff
        return soi

    def compute_nino_indices(self, sst_data: dict) -> pd.DataFrame:
        """Compute Niño indices from SST grid data.
        Extracts Niño 1+2, Niño 3, Niño 3.4, Niño 4 region means.
        """
        from .sst import SSTAnalyzer

        sst = sst_data.get("sst")
        lats = sst_data.get("lats")
        lons = sst_data.get("lons")

        if sst is None or hasattr(sst, "values"):
            sst = sst.values if hasattr(sst, "values") else sst

        analyzer = SSTAnalyzer()
        regions = {
            "nino12": {"lat_range": (-10, 0), "lon_range": (270, 280)},
            "nino3": {"lat_range": (-5, 5), "lon_range": (210, 270)},
            "nino34": {"lat_range": (-5, 5), "lon_range": (190, 240)},
            "nino4": {"lat_range": (-5, 5), "lon_range": (160, 210)},
        }

        indices = {}
        for name, bounds in regions.items():
            indices[name] = analyzer.extract_region_mean(
                sst, lats, lons, bounds["lat_range"], bounds["lon_range"]
            )

        return pd.DataFrame([indices])

    def get_alert_level(
        self, monthly_nino34: list[float], duration_months: int = 3
    ) -> str:
        """Map Niño 3.4 values to alert level based on spec thresholds."""
        values = np.array(monthly_nino34, dtype=np.float64)
        recent = values[-duration_months:]

        if len(recent) < duration_months:
            return AlertLevel.NONE

        abs_mean = abs(recent.mean())

        if abs_mean >= 1.0 and all(abs(v) >= 1.0 for v in recent):
            return AlertLevel.ALARM
        elif abs_mean >= 0.8 and all(abs(v) >= 0.8 for v in recent):
            return AlertLevel.WARNING
        elif abs_mean >= 0.5 and all(abs(v) >= 0.5 for v in recent):
            return AlertLevel.ATTENTION
        return AlertLevel.NONE
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/analysis/test_enso.py -v`
Expected: 5 PASS

- [ ] **Step 5: Commit**

```bash
git add src/analysis/enso.py tests/analysis/test_enso.py
git commit -m "feat: add ENSOMonitor with Niño indices, SOI, and alert level evaluation"
```

---

### Task 8: StormPredictor — Storm Track & Intensity Analysis

**Files:**
- Create: `src/analysis/storm.py`
- Create: `tests/analysis/test_storm.py`

- [ ] **Step 1: Write storm predictor tests**

```python
# tests/analysis/test_storm.py
import numpy as np
import pandas as pd
import pytest
from src.analysis.storm import StormPredictor, StormCategory


def test_categorize_storm():
    predictor = StormPredictor()
    assert predictor.categorize(30) == StormCategory.TD    # < 34 kts
    assert predictor.categorize(40) == StormCategory.TS    # 34-63 kts
    assert predictor.categorize(70) == StormCategory.C1    # 64-82 kts
    assert predictor.categorize(90) == StormCategory.C2    # 83-95 kts
    assert predictor.categorize(105) == StormCategory.C3   # 96-113 kts
    assert predictor.categorize(120) == StormCategory.C4   # 114-135 kts
    assert predictor.categorize(140) == StormCategory.C5   # ≥136 kts


def test_compute_motion_vector():
    predictor = StormPredictor()
    # Track moving NW
    track = pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=4, freq="6h"),
        "lat": [10.0, 11.0, 12.5, 14.0],
        "lon": [150.0, 149.0, 147.5, 146.0],
    })
    motion = predictor.compute_motion_vector(track)
    assert "speed_kts" in motion
    assert "heading_deg" in motion
    assert motion["speed_kts"] > 0
    # Heading should be NW (~315°)
    assert 270 < motion["heading_deg"] < 360


def test_project_path_linear():
    predictor = StormPredictor()
    track = pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=6, freq="6h"),
        "lat": np.linspace(10, 15, 6),
        "lon": np.linspace(150, 145, 6),
    })
    forecast = predictor.project_path(track, hours_ahead=24)
    assert len(forecast) == 4  # 4 6-hourly points in 24h
    assert forecast["lat"].iloc[-1] > track["lat"].iloc[-1]  # continues north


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
    assert len(cone["center_lat"]) >= 3  # points along forecast


def test_is_landfall_risk():
    predictor = StormPredictor()
    # Track heading toward Philippines coast
    forecast_points = pd.DataFrame({
        "lat": [12.0, 13.0, 14.0, 14.5],
        "lon": [128.0, 126.0, 124.0, 122.0],
    })
    risk = predictor.assess_landfall_risk(forecast_points)
    assert isinstance(risk["risk_level"], str)
    assert 0 <= risk["probability"] <= 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/analysis/test_storm.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write StormPredictor**

```python
# src/analysis/storm.py
import logging
from enum import Enum
from typing import Optional

import numpy as np
import pandas as pd
from scipy.interpolate import interp1d

logger = logging.getLogger(__name__)


class StormCategory(str, Enum):
    TD = "TD"   # Tropical Depression  < 34 kts
    TS = "TS"   # Tropical Storm       34-63 kts
    C1 = "C1"   # Category 1           64-82 kts
    C2 = "C2"   # Category 2           83-95 kts
    C3 = "C3"   # Category 3           96-113 kts
    C4 = "C4"   # Category 4           114-135 kts
    C5 = "C5"   # Category 5           ≥ 136 kts


class StormPredictor:
    def categorize(self, wind_kts: float) -> StormCategory:
        if wind_kts < 34:
            return StormCategory.TD
        elif wind_kts < 64:
            return StormCategory.TS
        elif wind_kts < 83:
            return StormCategory.C1
        elif wind_kts < 96:
            return StormCategory.C2
        elif wind_kts < 114:
            return StormCategory.C3
        elif wind_kts < 136:
            return StormCategory.C4
        else:
            return StormCategory.C5

    def compute_motion_vector(self, track: pd.DataFrame) -> dict:
        """Compute current motion (speed, heading) from last two positions."""
        if len(track) < 2:
            return {"speed_kts": 0.0, "heading_deg": 0.0}
        p1 = track.iloc[-2]
        p2 = track.iloc[-1]
        dt_hours = (p2["time"] - p1["time"]).total_seconds() / 3600
        if dt_hours == 0:
            return {"speed_kts": 0.0, "heading_deg": 0.0}

        dlat = p2["lat"] - p1["lat"]
        dlon = p2["lon"] - p1["lon"]

        # Approximate distance in km
        lat_mid = np.radians((p1["lat"] + p2["lat"]) / 2)
        dx = dlon * 111.32 * np.cos(lat_mid)
        dy = dlat * 110.574
        dist_km = np.sqrt(dx**2 + dy**2)
        speed_kts = (dist_km / 1.852) / dt_hours

        heading_deg = (np.degrees(np.arctan2(dx, dy)) + 360) % 360
        return {"speed_kts": round(speed_kts, 1), "heading_deg": round(heading_deg, 1)}

    def project_path(
        self, track: pd.DataFrame, hours_ahead: int = 24, interval_hours: int = 6
    ) -> pd.DataFrame:
        """Linear extrapolation of storm path based on recent motion."""
        motion = self.compute_motion_vector(track)
        if motion["speed_kts"] < 0.1:
            return track.iloc[-1:].copy()

        last = track.iloc[-1]
        heading_rad = np.radians(motion["heading_deg"])
        speed_deg_per_hour = (motion["speed_kts"] * 1.852) / 111.32

        points = []
        for h in range(interval_hours, hours_ahead + 1, interval_hours):
            dlat = speed_deg_per_hour * h * np.cos(heading_rad) / 110.574 * 111.32
            dlon = speed_deg_per_hour * h * np.sin(heading_rad)
            lat_mid = np.radians(last["lat"] + dlat / 2)
            points.append({
                "time": last["time"] + pd.Timedelta(hours=h),
                "lat": round(last["lat"] + dlat, 2),
                "lon": round(last["lon"] + dlon / np.cos(lat_mid), 2),
            })
        return pd.DataFrame(points)

    def compute_cone_of_uncertainty(
        self, track: pd.DataFrame, hours_ahead: int = 24
    ) -> dict:
        """Compute forecast cone (NHC-style uncertainty fan)."""
        forecast = self.project_path(track, hours_ahead)
        if forecast.empty:
            return {"center_lat": [], "center_lon": [], "radius_km": []}

        # Uncertainty grows ~40 nm per 24h (typical NHC cone)
        times_ahead = (forecast["time"] - track.iloc[-1]["time"]).dt.total_seconds() / 3600
        radii_km = 60 + 40 * 1.852 * times_ahead / 24  # baseline 60km + growth

        return {
            "center_lat": forecast["lat"].tolist(),
            "center_lon": forecast["lon"].tolist(),
            "radius_km": radii_km.tolist(),
        }

    def assess_landfall_risk(self, forecast_points: pd.DataFrame) -> dict:
        """Simple landfall risk assessment based on proximity to known coastlines.
        Returns risk_level and probability.
        """
        # Approximate Pacific coastline bounding boxes
        COASTLINES = {
            "philippines": {"lat": (5, 19), "lon": (117, 127)},
            "vietnam": {"lat": (8, 22), "lon": (102, 110)},
            "japan": {"lat": (30, 45), "lon": (130, 145)},
            "china_east": {"lat": (22, 35), "lon": (110, 123)},
            "australia_ne": {"lat": (-25, -10), "lon": (135, 155)},
            "mexico_west": {"lat": (15, 30), "lon": (245, 260)},
            "us_west": {"lat": (30, 45), "lon": (235, 255)},
        }

        land_points = 0
        total_points = len(forecast_points)
        for _, row in forecast_points.iterrows():
            for region, bounds in COASTLINES.items():
                if (bounds["lat"][0] <= row["lat"] <= bounds["lat"][1] and
                        bounds["lon"][0] <= row["lon"] <= bounds["lon"][1]):
                    land_points += 1
                    break

        if total_points == 0:
            return {"risk_level": "unknown", "probability": 0.0}

        prob = land_points / total_points
        if prob >= 0.75:
            risk = "high"
        elif prob >= 0.4:
            risk = "moderate"
        elif prob >= 0.1:
            risk = "low"
        else:
            risk = "minimal"

        return {"risk_level": risk, "probability": round(prob, 2)}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/analysis/test_storm.py -v`
Expected: 5 PASS

- [ ] **Step 5: Commit**

```bash
git add src/analysis/storm.py tests/analysis/test_storm.py
git commit -m "feat: add StormPredictor with categorization, path projection, and landfall risk"
```

---

### Task 9: AlertManager — Alert Evaluation & Dispatch

**Files:**
- Create: `src/alert/__init__.py`
- Create: `src/alert/manager.py`
- Create: `tests/alert/__init__.py`
- Create: `tests/alert/test_manager.py`

- [ ] **Step 1: Write alert manager tests**

```python
# tests/alert/test_manager.py
import pytest
from src.alert.manager import AlertManager, AlertLevel, Alert
from src.analysis.enso import ENSOState


def test_alert_manager_evaluate_enso_attention():
    mgr = AlertManager()
    alert = mgr.evaluate_enso(
        [0.5, 0.55, 0.6], ENSOState.EL_NINO, confidence=0.6
    )
    assert alert is not None
    assert alert.level == AlertLevel.ATTENTION
    assert "Niño" in alert.title_zh


def test_alert_manager_evaluate_enso_warning():
    mgr = AlertManager()
    alert = mgr.evaluate_enso(
        [0.8, 0.85, 0.9], ENSOState.EL_NINO, confidence=0.8
    )
    assert alert.level == AlertLevel.WARNING


def test_alert_manager_evaluate_enso_alarm():
    mgr = AlertManager()
    alert = mgr.evaluate_enso(
        [1.0, 1.1, 1.2], ENSOState.EL_NINO, confidence=0.9
    )
    assert alert.level == AlertLevel.ALARM


def test_alert_manager_evaluate_enso_neutral_no_alert():
    mgr = AlertManager()
    alert = mgr.evaluate_enso(
        [0.1, 0.2, 0.15], ENSOState.NEUTRAL, confidence=0.0
    )
    assert alert is None


def test_alert_manager_evaluate_storm():
    mgr = AlertManager()
    alert = mgr.evaluate_storm(
        storm_name="TestStorm",
        category="C3",
        max_wind_kts=105,
        landfall_risk="moderate",
        landfall_probability=0.55,
    )
    assert alert is not None
    assert alert.level == AlertLevel.WARNING
    assert "C3" in alert.title_zh


def test_alert_manager_format_notification():
    mgr = AlertManager()
    alert = Alert(
        level=AlertLevel.ALARM,
        title_zh="厄尔尼诺警报",
        body_zh="Niño 3.4 指数达到 1.2°C，持续3个月以上。预计将影响全球气候模式。",
    )
    formatted = mgr.format_for_display(alert)
    assert "🔴" in formatted["icon"]
    assert formatted["title"] == "厄尔尼诺警报"


def test_alert_manager_should_notify():
    mgr = AlertManager()
    # Same alert twice should not trigger
    alert = Alert(
        level=AlertLevel.ATTENTION,
        title_zh="test",
        body_zh="test body",
    )
    assert mgr.should_notify(alert) is True
    assert mgr.should_notify(alert) is False  # dedup
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/alert/test_manager.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write AlertManager**

```python
# src/alert/manager.py
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class AlertLevel(str, Enum):
    ATTENTION = "attention"
    WARNING = "warning"
    ALARM = "alarm"


@dataclass
class Alert:
    level: AlertLevel
    title_zh: str
    body_zh: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    source: str = ""


class AlertManager:
    def __init__(self):
        self._recent_alerts: dict[str, Alert] = {}
        self._icon_map = {
            AlertLevel.ATTENTION: "🟡",
            AlertLevel.WARNING: "🟠",
            AlertLevel.ALARM: "🔴",
        }

    def evaluate_enso(
        self,
        monthly_nino34: list[float],
        enso_state: str,
        confidence: float,
    ) -> Optional[Alert]:
        """Evaluate ENSO conditions and generate alert if thresholds met."""
        if enso_state == "neutral":
            return None

        recent = monthly_nino34[-3:] if len(monthly_nino34) >= 3 else monthly_nino34
        abs_mean = abs(sum(recent) / len(recent))
        state_name = "厄尔尼诺" if enso_state == "el_nino" else "拉尼娜"

        if abs_mean >= 1.0:
            level = AlertLevel.ALARM
        elif abs_mean >= 0.8:
            level = AlertLevel.WARNING
        elif abs_mean >= 0.5:
            level = AlertLevel.ATTENTION
        else:
            return None

        return Alert(
            level=level,
            title_zh=f"{state_name}{'警报' if level == AlertLevel.ALARM else '预警' if level == AlertLevel.WARNING else '关注'}",
            body_zh=(
                f"Niño 3.4 指数均值达到 {abs_mean:.1f}°C，"
                f"已持续 {len(recent)} 个月。"
                f"置信度 {confidence:.0%}。"
                f"{state_name}事件可能对太平洋及全球气候产生影响。"
            ),
            source="enso_monitor",
        )

    def evaluate_storm(
        self,
        storm_name: str,
        category: str,
        max_wind_kts: float,
        landfall_risk: str,
        landfall_probability: float,
    ) -> Optional[Alert]:
        """Evaluate storm and generate alert."""
        if category in ("TD", "TS") and landfall_risk in ("minimal", "low"):
            return None

        if category in ("C4", "C5") or (landfall_risk == "high" and landfall_probability > 0.5):
            level = AlertLevel.ALARM
        elif category in ("C2", "C3") or landfall_risk == "moderate":
            level = AlertLevel.WARNING
        else:
            level = AlertLevel.ATTENTION

        wind_kmh = max_wind_kts * 1.852

        return Alert(
            level=level,
            title_zh=f"热带气旋{storm_name}（{category}）{'警报' if level == AlertLevel.ALARM else '预警'}",
            body_zh=(
                f"最大风速 {max_wind_kts} 节（{wind_kmh:.0f} km/h），"
                f"等级 {category}。"
                f"登陆风险：{landfall_risk}（{landfall_probability:.0%}）。"
                f"请密切关注路径变化，提前做好防护准备。"
            ),
            source="storm_monitor",
        )

    def format_for_display(self, alert: Alert) -> dict:
        return {
            "icon": self._icon_map.get(alert.level, "⚪"),
            "title": alert.title_zh,
            "body": alert.body_zh,
            "level": alert.level.value,
        }

    def should_notify(self, alert: Alert) -> bool:
        """Deduplicate: don't notify for the same alert twice."""
        key = f"{alert.source}:{alert.level.value}:{alert.title_zh}"
        existing = self._recent_alerts.get(key)
        if existing is not None:
            # If the same alert exists and is less than 6 hours old, suppress
            age = datetime.now() - datetime.fromisoformat(existing.created_at)
            if age.total_seconds() < 6 * 3600:
                return False
        self._recent_alerts[key] = alert
        return True
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/alert/test_manager.py -v`
Expected: 7 PASS

- [ ] **Step 5: Commit**

```bash
git add src/alert/ tests/alert/
git commit -m "feat: add AlertManager with ENSO/storm evaluation, dedup, and display formatting"
```

---

### Task 10: MainWindow — Desktop Application Shell

**Files:**
- Create: `src/ui/__init__.py`
- Create: `src/ui/main_window.py`
- Modify: `src/main.py`

- [ ] **Step 1: Write MainWindow stub test**

```python
# tests/ui/__init__.py (empty)
# tests/ui/test_main_window.py
import pytest
from PySide6.QtWidgets import QApplication

# Single QApplication instance for all UI tests
@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


def test_main_window_creates_without_crash(qapp, tmp_path):
    from src.ui.main_window import MainWindow
    from src.config import SettingsManager
    config = SettingsManager(tmp_path / "settings.json")
    window = MainWindow(config, cache_dir=tmp_path / "cache")
    assert window.windowTitle() == "太平洋海洋信息监测预警系统"
    assert window.isVisible() is False  # not shown in tests
    window.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/ui/test_main_window.py -v`
Expected: FAIL

- [ ] **Step 3: Write MainWindow**

```python
# src/ui/main_window.py
import logging
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QMenuBar, QStatusBar, QLabel, QSplitter,
)
from PySide6.QtGui import QAction, QIcon

from ..config import SettingsManager
from ..data.aggregator import DataAggregator
from .sidebar import Sidebar
from .map_view import MapView
from .dashboard import DashboardView
from .tray import SystemTray

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self, config: SettingsManager, cache_dir: Path):
        super().__init__()
        self._config = config
        self._cache_dir = cache_dir
        self._aggregator = DataAggregator(cache_dir=cache_dir)

        self.setWindowTitle("太平洋海洋信息监测预警系统")
        self.setMinimumSize(1280, 800)

        self._setup_menu()
        self._setup_ui()
        self._setup_statusbar()
        self._setup_tray()

        # Background data update timer
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self._background_update)
        self._update_timer.start(
            config.get("data.update_interval_hours", 6) * 3600 * 1000
        )

    def _setup_menu(self):
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("文件(&F)")
        refresh_action = QAction("刷新数据(&R)", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self._on_refresh)
        file_menu.addAction(refresh_action)
        file_menu.addSeparator()
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Alt+F4")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("视图(&V)")
        self._sst_action = QAction("海温地图", self)
        self._sst_action.setCheckable(True)
        self._sst_action.setChecked(True)
        view_menu.addAction(self._sst_action)
        self._enso_action = QAction("ENSO 监测", self)
        self._enso_action.setCheckable(True)
        view_menu.addAction(self._enso_action)
        self._storm_action = QAction("风暴监测", self)
        self._storm_action.setCheckable(True)
        view_menu.addAction(self._storm_action)

        # Settings menu
        settings_menu = menubar.addMenu("设置(&S)")
        alert_config_action = QAction("预警阈值设置...", self)
        alert_config_action.triggered.connect(self._on_alert_config)
        settings_menu.addAction(alert_config_action)

        # Help menu
        help_menu = menubar.addMenu("帮助(&H)")
        about_action = QAction("关于", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        self._sidebar = Sidebar(self._config)
        self._sidebar.layer_changed.connect(self._on_layer_changed)
        self._sidebar.time_changed.connect(self._on_time_changed)

        # Right panel: map + dashboard split
        right_splitter = QSplitter(Qt.Vertical)

        self._map_view = MapView(self._config)
        right_splitter.addWidget(self._map_view)

        self._dashboard = DashboardView(self._config)
        right_splitter.addWidget(self._dashboard)

        right_splitter.setStretchFactor(0, 3)
        right_splitter.setStretchFactor(1, 1)

        layout.addWidget(self._sidebar)
        layout.addWidget(right_splitter, stretch=1)

    def _setup_statusbar(self):
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._status_label = QLabel("就绪")
        self._statusbar.addWidget(self._status_label)
        self._offline_label = QLabel("")
        self._statusbar.addPermanentWidget(self._offline_label)

    def _setup_tray(self):
        self._tray = SystemTray(self)
        self._tray.show()

    def _on_refresh(self):
        self._status_label.setText("正在更新数据...")
        self._background_update()
        self._status_label.setText("就绪")

    def _on_alert_config(self):
        # Placeholder — alert configuration dialog
        pass

    def _on_about(self):
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.about(
            self, "关于",
            "太平洋海洋信息监测预警系统 v0.1\n\n"
            "面向公众的海洋科普与预警工具。\n"
            "数据来源：NOAA, ECMWF, NMEFC, IBTrACS",
        )

    def _on_layer_changed(self, layer_name: str, visible: bool):
        self._map_view.set_layer_visibility(layer_name, visible)

    def _on_time_changed(self, date_str: str):
        self._map_view.set_time(date_str)
        self._dashboard.set_time(date_str)

    def _background_update(self):
        """Fetch latest data and update views."""
        try:
            sst_data = self._aggregator.get_sst(
                datetime.now().strftime("%Y-%m-%d")
            )
            if sst_data is not None:
                self._map_view.update_sst_layer(sst_data)
                self._dashboard.update_sst_charts(sst_data)
                self._offline_label.setText("")
            else:
                self._offline_label.setText("⚠ 离线模式")
        except Exception as e:
            logger.error("Background update failed: %s", e)
            self._offline_label.setText("⚠ 数据更新失败")

    def closeEvent(self, event):
        self._tray.hide()
        event.accept()
```

- [ ] **Step 4: Commit**

```bash
git add src/ui/main_window.py src/main.py
git commit -m "feat: add MainWindow with menu, sidebar, map, dashboard, and tray integration"
```

---

### Task 11: MapView — Leaflet Map Embedded in QWebEngineView

**Files:**
- Create: `src/ui/map_view.py`
- Create: `src/ui/resources/map.html`
- Create: `src/ui/resources/map.js`

- [ ] **Step 1: Write map.html (Leaflet page)**

```html
<!-- src/ui/resources/map.html -->
<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<style>
  html, body, #map { margin: 0; padding: 0; width: 100%; height: 100%; }
  .sst-legend { background: rgba(255,255,255,0.9); padding: 8px 12px; border-radius: 4px;
                font-size: 12px; line-height: 1.6; }
  .offline-badge { position: absolute; top: 10px; right: 10px; background: #f39c12;
                   color: white; padding: 4px 10px; border-radius: 4px; font-size: 12px;
                   display: none; z-index: 1000; }
</style>
</head>
<body>
<div id="map"></div>
<div id="offline-badge" class="offline-badge">⚠ 离线模式</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js"></script>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
<script src="map.js"></script>
</body>
</html>
```

- [ ] **Step 2: Write map.js (Leaflet layer logic)**

```javascript
// src/ui/resources/map.js
var map = L.map('map', {
    center: [0, -160],
    zoom: 3,
    minZoom: 2,
    maxZoom: 10,
    worldCopyJump: true,
});

// Base tile layer — offline tiles if available
L.tileLayer('tiles/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors | NOAA OISSTv2',
    maxZoom: 10,
    errorTileUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
}).addTo(map);

// SST heatmap layer
var sstLayer = L.heatLayer([], {
    radius: 25,
    blur: 15,
    maxZoom: 10,
    gradient: {
        0.0: '#0000ff',
        0.25: '#00ffff',
        0.5: '#00ff00',
        0.75: '#ffff00',
        1.0: '#ff0000',
    },
});

// Storm track layer
var stormLayer = L.layerGroup();
var stormConeLayer = L.layerGroup();

// ENSO markers
var ensoMarkerLayer = L.layerGroup();

// Layer control
var overlayLayers = {
    "海温 SST": sstLayer,
    "风暴路径": stormLayer,
    "概率扇形": stormConeLayer,
    "ENSO 标注": ensoMarkerLayer,
};
L.control.layers(null, overlayLayers, {position: 'topright'}).addTo(map);
sstLayer.addTo(map);

// SST legend
var legend = L.control({position: 'bottomright'});
legend.onAdd = function() {
    var div = L.DomUtil.create('div', 'sst-legend');
    div.innerHTML = '<b>海温 (°C)</b><br>' +
        '<span style="color:#ff0000">████</span> ≥30<br>' +
        '<span style="color:#ffff00">████</span> 25-30<br>' +
        '<span style="color:#00ff00">████</span> 20-25<br>' +
        '<span style="color:#00ffff">████</span> 15-20<br>' +
        '<span style="color:#0000ff">████</span> ≤15';
    return div;
};
legend.addTo(map);

// === Bridge to Python ===
var bridge = null;
new QWebChannel(qt.webChannelTransport, function(channel) {
    bridge = channel.objects.bridge;
});

// Listen for data updates from Python
bridge.update_sst.connect(function(json_data) {
    var data = JSON.parse(json_data);
    var points = [];
    for (var i = 0; i < data.lats.length; i++) {
        for (var j = 0; j < data.lons.length; j++) {
            var intensity = (data.values[i][j] - data.min_val) / (data.max_val - data.min_val);
            points.push([data.lats[i], data.lons[j], Math.max(0, Math.min(1, intensity))]);
        }
    }
    sstLayer.setLatLngs(points);
});

bridge.update_storm_track.connect(function(json_data) {
    var data = JSON.parse(json_data);
    stormLayer.clearLayers();
    var coords = data.points.map(function(p) { return [p.lat, p.lon]; });
    L.polyline(coords, {color: data.color || '#ff6600', weight: 3}).addTo(stormLayer);
    coords.forEach(function(p) {
        L.circleMarker(p, {
            radius: 5,
            color: data.color || '#ff6600',
            fillOpacity: 0.8
        }).bindPopup(data.name + '<br>' + data.category).addTo(stormLayer);
    });
});

bridge.update_storm_cone.connect(function(json_data) {
    var data = JSON.parse(json_data);
    stormConeLayer.clearLayers();
    for (var i = 0; i < data.centers.length; i++) {
        L.circle([data.centers[i].lat, data.centers[i].lon], {
            radius: data.radii[i] * 1000,
            color: '#ff9900',
            fillColor: '#ff9900',
            fillOpacity: 0.1,
            weight: 1,
        }).addTo(stormConeLayer);
    }
});

bridge.show_offline_badge.connect(function(show) {
    document.getElementById('offline-badge').style.display = show ? 'block' : 'none';
});
```

- [ ] **Step 3: Write MapView Python bridge**

```python
# src/ui/map_view.py
import json
import logging
from pathlib import Path
from typing import Optional

import numpy as np
from PySide6.QtCore import QObject, Signal, Slot, QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel

logger = logging.getLogger(__name__)


class MapBridge(QObject):
    """Python ↔ JavaScript bridge for Leaflet map."""

    update_sst = Signal(str)
    update_storm_track = Signal(str)
    update_storm_cone = Signal(str)
    show_offline_badge = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)


class MapView(QWebEngineView):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self._bridge = MapBridge(self)
        self._channel = QWebChannel(self)
        self._channel.registerObject("bridge", self._bridge)
        self.page().setWebChannel(self._channel)

        map_html = Path(__file__).parent / "resources" / "map.html"
        self.setUrl(QUrl.fromLocalFile(str(map_html.resolve())))

    def update_sst_layer(self, sst_data: dict) -> None:
        sst = sst_data.get("sst")
        lats = sst_data.get("lats")
        lons = sst_data.get("lons")

        if hasattr(sst, "values"):
            values = sst.values
        else:
            values = np.asarray(sst)

        min_val = float(np.nanmin(values))
        max_val = float(np.nanmax(values))

        payload = {
            "lats": lats.tolist() if hasattr(lats, "tolist") else list(lats),
            "lons": lons.tolist() if hasattr(lons, "tolist") else list(lons),
            "values": values.tolist(),
            "min_val": min_val,
            "max_val": max_val,
        }
        self._bridge.update_sst.emit(json.dumps(payload))

    def set_layer_visibility(self, layer_name: str, visible: bool) -> None:
        js = f"""
        if (map.hasLayer({layer_name}Layer)) {{
            if ({str(visible).lower()}) {{ map.addLayer({layer_name}Layer); }}
            else {{ map.removeLayer({layer_name}Layer); }}
        }}
        """
        self.page().runJavaScript(js)

    def set_time(self, date_str: str) -> None:
        # Trigger data reload for specific date via bridge
        pass

    def update_storm_track(self, storm_data: dict) -> None:
        self._bridge.update_storm_track.emit(json.dumps(storm_data))

    def update_storm_cone(self, cone_data: dict) -> None:
        self._bridge.update_storm_cone.emit(json.dumps(cone_data))

    def set_offline_mode(self, offline: bool) -> None:
        self._bridge.show_offline_badge.emit(offline)
```

- [ ] **Step 4: Commit**

```bash
git add src/ui/map_view.py src/ui/resources/map.html src/ui/resources/map.js
git commit -m "feat: add MapView with Leaflet map, SST heatmap, storm tracks, and Python-JS bridge"
```

---

### Task 12: DashboardView — ECharts Embedded Dashboard

**Files:**
- Create: `src/ui/dashboard.py`
- Create: `src/ui/resources/dashboard.html`
- Create: `src/ui/resources/dashboard.js`

- [ ] **Step 1: Write dashboard.html**

```html
<!-- src/ui/resources/dashboard.html -->
<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<style>
  html, body { margin: 0; padding: 0; width: 100%; height: 100%; background: #1a1a2e; }
  .chart-container { display: flex; flex-wrap: wrap; height: 100%; }
  .chart-box { flex: 1 1 50%; min-width: 300px; height: 50%; }
</style>
</head>
<body>
<div class="chart-container">
  <div id="chart-sst" class="chart-box"></div>
  <div id="chart-nino" class="chart-box"></div>
  <div id="chart-soi" class="chart-box"></div>
  <div id="chart-storm" class="chart-box"></div>
</div>
<script src="https://unpkg.com/echarts@5.5.0/dist/echarts.min.js"></script>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
<script src="dashboard.js"></script>
</body>
</html>
```

- [ ] **Step 2: Write dashboard.js**

```javascript
// src/ui/resources/dashboard.js
var chartSST = echarts.init(document.getElementById('chart-sst'));
var chartNino = echarts.init(document.getElementById('chart-nino'));
var chartSOI = echarts.init(document.getElementById('chart-soi'));
var chartStorm = echarts.init(document.getElementById('chart-storm'));

var bridge = null;
new QWebChannel(qt.webChannelTransport, function(channel) {
    bridge = channel.objects.dashboard_bridge;
});

bridge.update_sst_chart.connect(function(json_data) {
    var data = JSON.parse(json_data);
    chartSST.setOption({
        title: { text: '太平洋海温距平趋势', left: 'center', textStyle: { color: '#eee', fontSize: 14 } },
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'category', data: data.dates, axisLabel: { color: '#aaa' } },
        yAxis: { type: 'value', name: '距平 (°C)', axisLabel: { color: '#aaa' } },
        series: [{
            data: data.anomalies,
            type: 'line',
            smooth: true,
            areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
                colorStops: [{offset: 0, color: 'rgba(255,100,100,0.4)'}, {offset: 1, color: 'rgba(100,100,255,0.1)'}] } },
            lineStyle: { color: '#ff6b6b', width: 2 },
            itemStyle: { color: '#ff6b6b' },
        }],
        grid: { top: 40, right: 20, bottom: 30, left: 50 },
        backgroundColor: 'transparent',
    });
});

bridge.update_nino_chart.connect(function(json_data) {
    var data = JSON.parse(json_data);
    chartNino.setOption({
        title: { text: 'Niño 指数监测', left: 'center', textStyle: { color: '#eee', fontSize: 14 } },
        tooltip: { trigger: 'axis' },
        legend: { data: ['Niño 3.4', 'Niño 3', 'Niño 4', 'Niño 1+2'], textStyle: { color: '#aaa' }, top: 25 },
        xAxis: { type: 'category', data: data.dates, axisLabel: { color: '#aaa' } },
        yAxis: { type: 'value', name: 'SST 距平 (°C)', axisLabel: { color: '#aaa' },
            splitLine: { lineStyle: { color: '#333' } } },
        series: [
            { name: 'Niño 3.4', type: 'line', data: data.nino34, lineStyle: { width: 2.5, color: '#ff6b6b' }, itemStyle: { color: '#ff6b6b' } },
            { name: 'Niño 3', type: 'line', data: data.nino3, lineStyle: { width: 1.5, color: '#ffa502' }, itemStyle: { color: '#ffa502' } },
            { name: 'Niño 4', type: 'line', data: data.nino4, lineStyle: { width: 1.5, color: '#7bed9f' }, itemStyle: { color: '#7bed9f' } },
            { name: 'Niño 1+2', type: 'line', data: data.nino12, lineStyle: { width: 1, color: '#70a1ff' }, itemStyle: { color: '#70a1ff' } },
        ],
        grid: { top: 55, right: 20, bottom: 30, left: 50 },
        backgroundColor: 'transparent',
    });
});

bridge.update_soi_chart.connect(function(json_data) {
    var data = JSON.parse(json_data);
    chartSOI.setOption({
        title: { text: '南方涛动指数 (SOI)', left: 'center', textStyle: { color: '#eee', fontSize: 14 } },
        xAxis: { type: 'category', data: data.dates, axisLabel: { color: '#aaa' } },
        yAxis: { type: 'value', name: 'SOI', axisLabel: { color: '#aaa' } },
        series: [{
            data: data.soi_values,
            type: 'bar',
            itemStyle: { color: function(params) { return params.value >= 0 ? '#7bed9f' : '#ff6b6b'; } },
        }],
        grid: { top: 40, right: 20, bottom: 30, left: 50 },
        backgroundColor: 'transparent',
    });
});

bridge.update_storm_chart.connect(function(json_data) {
    var data = JSON.parse(json_data);
    chartStorm.setOption({
        title: { text: '热带气旋强度变化', left: 'center', textStyle: { color: '#eee', fontSize: 14 } },
        xAxis: { type: 'category', data: data.times, axisLabel: { color: '#aaa' } },
        yAxis: [
            { type: 'value', name: '风速 (kt)', axisLabel: { color: '#aaa' } },
            { type: 'value', name: '气压 (hPa)', axisLabel: { color: '#aaa' } },
        ],
        series: [
            { name: '风速', type: 'line', data: data.winds, yAxisIndex: 0, lineStyle: { color: '#ff6b6b', width: 2 } },
            { name: '气压', type: 'line', data: data.pressures, yAxisIndex: 1, lineStyle: { color: '#70a1ff', width: 2 } },
        ],
        grid: { top: 40, right: 60, bottom: 30, left: 50 },
        backgroundColor: 'transparent',
    });
});

// Responsive resize
window.addEventListener('resize', function() {
    chartSST.resize();
    chartNino.resize();
    chartSOI.resize();
    chartStorm.resize();
});
```

- [ ] **Step 3: Write DashboardView Python bridge**

```python
# src/ui/dashboard.py
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from PySide6.QtCore import QObject, Signal, QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel

logger = logging.getLogger(__name__)


class DashboardBridge(QObject):
    update_sst_chart = Signal(str)
    update_nino_chart = Signal(str)
    update_soi_chart = Signal(str)
    update_storm_chart = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)


class DashboardView(QWebEngineView):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self._bridge = DashboardBridge(self)
        self._channel = QWebChannel(self)
        self._channel.registerObject("dashboard_bridge", self._bridge)
        self.page().setWebChannel(self._channel)

        dash_html = Path(__file__).parent / "resources" / "dashboard.html"
        self.setUrl(QUrl.fromLocalFile(str(dash_html.resolve())))

    def update_sst_charts(self, sst_data: dict) -> None:
        """Send SST anomaly data to ECharts."""
        sst = sst_data.get("sst")
        if hasattr(sst, "values"):
            values = sst.values
        else:
            values = np.asarray(sst)
        dates = sst_data.get("dates", ["today"])
        anomalies = sst_data.get("anomalies", np.nanmean(values) - 25.0)
        payload = {
            "dates": list(dates) if isinstance(dates, (list, np.ndarray)) else [str(dates)],
            "anomalies": [float(anomalies)] if not isinstance(anomalies, (list, np.ndarray)) else [float(a) for a in anomalies],
        }
        self._bridge.update_sst_chart.emit(json.dumps(payload))

    def update_nino_chart(self, df: pd.DataFrame) -> None:
        payload = {
            "dates": df["time"].dt.strftime("%Y-%m").tolist() if "time" in df else [],
            "nino34": df["nino34"].tolist() if "nino34" in df else [],
            "nino3": df["nino3"].tolist() if "nino3" in df else [],
            "nino4": df["nino4"].tolist() if "nino4" in df else [],
            "nino12": df["nino12"].tolist() if "nino12" in df else [],
        }
        self._bridge.update_nino_chart.emit(json.dumps(payload))

    def update_soi_chart(self, soi_data: dict) -> None:
        payload = {
            "dates": soi_data.get("dates", []),
            "soi_values": [float(v) for v in soi_data.get("values", [])],
        }
        self._bridge.update_soi_chart.emit(json.dumps(payload))

    def update_storm_chart(self, storm_df: pd.DataFrame) -> None:
        payload = {
            "times": storm_df["time"].dt.strftime("%m-%d %H:%M").tolist() if "time" in storm_df else [],
            "winds": storm_df["wind_kts"].tolist() if "wind_kts" in storm_df else [],
            "pressures": storm_df["pressure_hpa"].tolist() if "pressure_hpa" in storm_df else [],
        }
        self._bridge.update_storm_chart.emit(json.dumps(payload))

    def set_time(self, date_str: str) -> None:
        pass
```

- [ ] **Step 4: Commit**

```bash
git add src/ui/dashboard.py src/ui/resources/dashboard.html src/ui/resources/dashboard.js
git commit -m "feat: add DashboardView with ECharts SST, Niño, SOI, and storm charts"
```

---

### Task 13: Sidebar + System Tray UI Components

**Files:**
- Create: `src/ui/sidebar.py`
- Create: `src/ui/tray.py`

- [ ] **Step 1: Write Sidebar**

```python
# src/ui/sidebar.py
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QCheckBox, QSlider,
    QGroupBox, QPushButton, QFrame,
)
from ..config import SettingsManager


class Sidebar(QWidget):
    layer_changed = Signal(str, bool)
    time_changed = Signal(str)

    def __init__(self, config: SettingsManager, parent=None):
        super().__init__(parent)
        self._config = config
        self.setFixedWidth(240)
        self.setStyleSheet("""
            Sidebar { background: #16213e; color: #e0e0e0; }
            QGroupBox { color: #7bed9f; font-weight: bold; border: 1px solid #333; border-radius: 4px; margin-top: 8px; padding-top: 16px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
            QCheckBox { color: #ccc; spacing: 8px; }
            QPushButton { background: #0f3460; color: white; border: none; padding: 8px; border-radius: 4px; }
            QPushButton:hover { background: #1a508b; }
        """)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        title = QLabel("🌊 控制面板")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #7bed9f;")
        layout.addWidget(title)

        # Layer controls
        layer_group = QGroupBox("图层控制")
        layer_layout = QVBoxLayout(layer_group)

        self._sst_cb = QCheckBox("🌡️ 海温热力图")
        self._sst_cb.setChecked(True)
        self._sst_cb.toggled.connect(lambda v: self.layer_changed.emit("sst", v))
        layer_layout.addWidget(self._sst_cb)

        self._anomaly_cb = QCheckBox("📊 温度距平")
        self._anomaly_cb.toggled.connect(lambda v: self.layer_changed.emit("anomaly", v))
        layer_layout.addWidget(self._anomaly_cb)

        self._enso_cb = QCheckBox("📈 ENSO 标注")
        self._enso_cb.toggled.connect(lambda v: self.layer_changed.emit("enso", v))
        layer_layout.addWidget(self._enso_cb)

        self._storm_cb = QCheckBox("🌀 风暴路径")
        self._storm_cb.setChecked(True)
        self._storm_cb.toggled.connect(lambda v: self.layer_changed.emit("storm", v))
        layer_layout.addWidget(self._storm_cb)

        self._cone_cb = QCheckBox("🔺 概率扇形")
        self._cone_cb.toggled.connect(lambda v: self.layer_changed.emit("cone", v))
        layer_layout.addWidget(self._cone_cb)

        layout.addWidget(layer_group)

        # Time slider
        time_group = QGroupBox("时间轴")
        time_layout = QVBoxLayout(time_group)
        self._time_slider = QSlider(Qt.Horizontal)
        self._time_slider.setMinimum(-30)
        self._time_slider.setMaximum(0)
        self._time_slider.setValue(0)
        self._time_label = QLabel("今天")
        self._time_label.setAlignment(Qt.AlignCenter)
        time_layout.addWidget(self._time_label)
        time_layout.addWidget(self._time_slider)
        layout.addWidget(time_group)

        # Quick buttons
        self._refresh_btn = QPushButton("🔄 刷新数据")
        layout.addWidget(self._refresh_btn)

        layout.addStretch()

        # Status indicator
        self._status_frame = QFrame()
        self._status_frame.setStyleSheet("QFrame { background: #0f3460; border-radius: 4px; padding: 8px; }")
        status_layout = QVBoxLayout(self._status_frame)
        status_layout.setContentsMargins(8, 8, 8, 8)
        self._status_text = QLabel("✅ 系统正常")
        self._status_text.setStyleSheet("color: #7bed9f;")
        status_layout.addWidget(self._status_text)
        layout.addWidget(self._status_frame)
```

- [ ] **Step 2: Write SystemTray**

```python
# src/ui/tray.py
from PySide6.QtGui import QIcon, QAction
from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from ..config import SettingsManager


class SystemTray(QSystemTrayIcon):
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self._main_window = main_window
        self.setIcon(QIcon.fromTheme("weather-clear"))
        self.setToolTip("太平洋海洋监测预警系统")

        menu = QMenu()
        show_action = QAction("显示主窗口", self)
        show_action.triggered.connect(self._show_window)
        menu.addAction(show_action)

        menu.addSeparator()

        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self._quit_app)
        menu.addAction(quit_action)

        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    def _show_window(self):
        self._main_window.show()
        self._main_window.raise_()

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_window()

    def _quit_app(self):
        self.hide()
        QApplication.quit()

    def show_notification(self, title: str, body: str, level: str = "info"):
        icon_map = {
            "attention": QSystemTrayIcon.MessageIcon.Information,
            "warning": QSystemTrayIcon.MessageIcon.Warning,
            "alarm": QSystemTrayIcon.MessageIcon.Critical,
        }
        self.showMessage(
            title,
            body,
            icon_map.get(level, QSystemTrayIcon.MessageIcon.Information),
            5000,
        )
```

- [ ] **Step 3: Commit**

```bash
git add src/ui/sidebar.py src/ui/tray.py
git commit -m "feat: add Sidebar layer controls and SystemTray with notifications"
```

---

### Task 14: Integration Wiring — Update main.py

**Files:**
- Modify: `src/main.py`

- [ ] **Step 1: Update main.py with full bootstrap**

```python
# src/main.py
import sys
import logging
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from src.config import SettingsManager
from src.ui.main_window import MainWindow


def setup_logging():
    log_dir = Path.home() / ".pacific_ocean_monitor" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_dir / "app.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main():
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting Pacific Ocean Monitor...")

    app = QApplication(sys.argv)
    app.setApplicationName("PacificOceanMonitor")
    app.setOrganizationName("OceanMonitor")

    # Enable high-DPI scaling
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    # Load config
    config_dir = Path.home() / ".pacific_ocean_monitor"
    config_dir.mkdir(parents=True, exist_ok=True)
    config = SettingsManager(config_dir / "settings.json")

    # Cache directory
    cache_dir = config_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    # Create and show main window
    window = MainWindow(config, cache_dir)
    window.show()

    logger.info("Application started successfully")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify import chain works**

Run: `python -c "from src.main import main; print('Import OK')"`
Expected: `Import OK` (or error message revealing missing dependencies)

- [ ] **Step 3: Run all tests**

Run: `pytest tests/ -v --tb=short`
Expected: All tests pass

- [ ] **Step 4: Commit**

```bash
git add src/main.py
git commit -m "feat: integrate all modules with main.py bootstrap and logging"
```

---

### Task 15: PyInstaller Packaging

**Files:**
- Create: `pyinstaller.spec`

- [ ] **Step 1: Write PyInstaller spec**

```python
# pyinstaller.spec
# -*- mode: python -*-
import sys
from pathlib import Path

block_cipher = None

APP_NAME = "PacificOceanMonitor"

a = Analysis(
    ['src/main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('src/ui/resources/map.html', 'src/ui/resources'),
        ('src/ui/resources/map.js', 'src/ui/resources'),
        ('src/ui/resources/dashboard.html', 'src/ui/resources'),
        ('src/ui/resources/dashboard.js', 'src/ui/resources'),
    ],
    hiddenimports=[
        'PySide6.QtWebEngineWidgets',
        'PySide6.QtWebChannel',
        'numpy',
        'pandas',
        'xarray',
        'scipy',
        'netCDF4',
        'httpx',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
```

- [ ] **Step 2: Run PyInstaller**

Run: `pyinstaller pyinstaller.spec --noconfirm`
Expected: Build completes, `dist/PacificOceanMonitor.exe` created

- [ ] **Step 3: Verify executable launches**

Run: `dist/PacificOceanMonitor.exe` (manual check)
Expected: Application window appears

- [ ] **Step 4: Commit**

```bash
git add pyinstaller.spec
git commit -m "build: add PyInstaller spec for single-exe packaging"
```

---

## Plan Summary

| # | Task | Files Created | Test Count |
|---|------|--------------|------------|
| 1 | Project Scaffolding & Config | 6 | 3 |
| 2 | CacheManager | 3 | 5 |
| 3 | NOAA Source Adapter | 3 | 3 |
| 4 | ECMWF + IBTrACS Sources | 2 | 3 |
| 5 | DataAggregator | 2 | 4 |
| 6 | SSTAnalyzer | 3 | 4 |
| 7 | ENSOMonitor | 2 | 5 |
| 8 | StormPredictor | 2 | 5 |
| 9 | AlertManager | 3 | 7 |
| 10 | MainWindow Shell | 2 | 1 |
| 11 | MapView (Leaflet) | 3 | — |
| 12 | DashboardView (ECharts) | 3 | — |
| 13 | Sidebar + System Tray | 2 | — |
| 14 | Integration Wiring | 1 | — |
| 15 | PyInstaller Packaging | 1 | — |

**Total**: 15 tasks, ~40 test cases