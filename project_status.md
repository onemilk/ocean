# Project Status — Pacific Ocean Monitor

**Date:** 2026-05-31  
**Branch:** `master`  
**Remote:** `https://github.com/onemilk/ocean`

---

## Completed Tasks

### 1. ✅ Fix deprecation warnings: remove high-DPI attributes from main.py
- **File:** `src/main.py`
- **Change:** Removed `Qt.AA_EnableHighDpiScaling` and `Qt.AA_UseHighDpiPixmaps` (deprecated in Qt6/PySide6, always-on by default). Also removed unused `from PySide6.QtCore import Qt`.
- **Commit:** `db69db9`

### 2. ✅ Fix JS library loading: bundle Leaflet and ECharts locally
- **Files:** `src/ui/resources/map.html`, `src/ui/resources/dashboard.html`
- **Root cause:** QWebEngineView blocks remote scripts loaded from `file:///` pages (Chromium security policy). CDN URLs from `unpkg.com` never resolved → `L is not defined`, `echarts is not defined`.
- **Change:** Downloaded `leaflet.js` (148 KB), `leaflet.css` (15 KB), `leaflet-heat.js` (5 KB), `echarts.min.js` (1 MB) to `src/ui/resources/`. Updated HTML `<script>` and `<link>` tags to use local relative paths.
- **Side benefit:** App now works fully offline.
- **Commit:** `db69db9`

### 3. ✅ Fix xarray NetCDF backend: use h5netcdf engine for BytesIO support
- **Files:** `src/data/sources/noaa.py`, `src/data/sources/ecmwf.py`
- **Root cause:** `xr.open_dataset(io.BytesIO(...))` without explicit `engine=` — the `netcdf4` engine does not support file-like objects (BytesIO). Xarray's auto-detection silently fails through all backends with the misleading error: "did not find a match in any of xarray's currently installed IO backends".
- **Change:** Added `engine="h5netcdf"` to all three `xr.open_dataset()` calls. `h5netcdf` supports BytesIO and is already installed.
- **Commit:** `db69db9`

---

## Known Issues (Not Yet Fixed)

### A. Data source URLs returning non-NetCDF responses
- **NOAA OISST v2:** Returns HTML (`b'<!DOCTYP'...`) — likely a redirect page or 404. The URL pattern `https://www.ncei.noaa.gov/data/.../oisst-avhrr-v02r01.YYYYMMDD.nc` may have changed or requires a different endpoint.
- **ECMWF ERA5:** Returns JSON (`b'{"messag'...`) — the CDS API (`https://cds.climate.copernicus.eu/api/v2/...`) requires authentication (API key). The current code does not include auth headers.
- **Current behavior:** The app handles these failures gracefully — logs errors, falls back to next source, warns "All sources failed for SST" when both fail. The map/dashboard load with empty data.

### B. CRLF line-ending warnings on Windows
- Git warns about LF→CRLF conversion on commit. This is cosmetic but could be silenced with a `.gitattributes` file.

---

## Architecture Overview

```
src/
├── main.py                    # Entry point — QApplication, logging, config, launches MainWindow
├── config.py                  # SettingsManager — JSON config at ~/.pacific-ocean-monitor/settings.json
├── data/
│   ├── aggregator.py          # DataAggregator — orchestrates sources, fallback logic
│   └── sources/
│       ├── base.py            # BaseSource — HTTP retry logic
│       ├── noaa.py            # NOAASource — NOAA OISSTv2 NetCDF over HTTP
│       ├── ecmwf.py           # ECMWFSource — ERA5 NetCDF over CDS API
│       └── ibtracs.py         # IBTrACS source — storm track data
├── ui/
│   ├── main_window.py         # MainWindow — QMainWindow, layout, background update cycle
│   ├── map_view.py            # MapView — QWebEngineView + Leaflet.js via QWebChannel bridge
│   ├── dashboard.py           # DashboardView — QWebEngineView + ECharts via QWebChannel bridge
│   ├── tray.py                # SystemTray — system tray icon with notifications
│   └── resources/
│       ├── map.html / map.js              # Leaflet map page + Python-JS bridge handlers
│       ├── dashboard.html / dashboard.js  # ECharts dashboard page + bridge handlers
│       ├── leaflet.js / leaflet.css       # Leaflet 1.9.4 (local)
│       ├── leaflet-heat.js               # Leaflet.heat 0.2.0 (local)
│       └── echarts.min.js                # ECharts 5.5.0 (local)
```

### Key Design Decisions
1. **QWebEngineView + QWebChannel** bridge for Python ↔ JavaScript communication (map layers, chart data).
2. **Local JS libraries** — no CDN dependency, works offline.
3. **Data source fallback chain** — `NOAA → ECMWF → log warning`. Each source returns `None` on failure, aggregator tries next.
4. **`_resource_path()` helper** — uses `sys._MEIPASS` when frozen (PyInstaller), `__file__` when running from source.
5. **Config/cache directories** under `~/.pacific-ocean-monitor/`.

---

## TODO / Next Steps

1. **Fix data source URLs** — Investigate correct NOAA OISSTv2 endpoint (the URL structure may have changed) and add ECMWF CDS API authentication.
2. **Add local cached data** — Store last successful fetch in `~/.pacific-ocean-monitor/cache/` so the app can display stale data when sources are unreachable.
3. **Fix CRLF warnings** — Add `.gitattributes` to normalize line endings.
4. **Tests** — No test suite currently exists. Add unit tests for data sources, config, and aggregator.

---

## Running the App

```bash
cd C:\Users\stephen\AppData\Roaming\JetBrains\PyCharm2025.1\light-edit
python -m src.main
```

## Building (PyInstaller)

```bash
pyinstaller PacificOceanMonitor.spec
```