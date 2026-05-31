"""DashboardView widget — ECharts dashboard embedded in QWebEngineView.

Provides four interactive charts: SST anomaly trend, Niño indices,
Southern Oscillation Index (SOI), and storm intensity evolution.
"""
import json
import logging
import sys
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from PySide6.QtCore import QObject, Signal, QUrl
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView

logger = logging.getLogger(__name__)


def _resource_path(filename: str) -> Path:
    """Resolve a resource file path, supporting both dev and PyInstaller frozen modes."""
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS) / "src" / "ui" / "resources"
    else:
        base = Path(__file__).parent / "resources"
    return base / filename


class DashboardBridge(QObject):
    """Python ↔ JavaScript bridge for ECharts dashboard communication.

    Each signal carries a JSON-encoded payload matching the
    expected chart data format in dashboard.js.
    """

    update_sst_chart = Signal(str)
    update_nino_chart = Signal(str)
    update_soi_chart = Signal(str)
    update_storm_chart = Signal(str)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)


class DashboardView(QWebEngineView):
    """ECharts-powered analytics dashboard for oceanographic data.

    Embeds four ECharts charts via QWebEngineView and communicates
    with JavaScript through a QWebChannel bridge.

    Charts:
        - SST anomaly time series
        - Niño indices (1+2, 3, 3.4, 4)
        - Southern Oscillation Index (SOI) bar chart
        - Storm intensity (wind + pressure) dual-axis chart
    """

    def __init__(self, config=None, parent=None) -> None:
        super().__init__(parent)
        self._config = config
        self._page_loaded = False

        # Set up QWebChannel bridge
        self._bridge = DashboardBridge(self)
        self._channel = QWebChannel(self)
        self._channel.registerObject("dashboard_bridge", self._bridge)
        self.page().setWebChannel(self._channel)

        # Load the ECharts HTML page (works in both dev and frozen modes)
        dash_html = _resource_path("dashboard.html")
        resolved = dash_html.resolve()
        if not resolved.exists():
            logger.error("Dashboard HTML not found at %s", resolved)
        self.setUrl(QUrl.fromLocalFile(str(resolved)))

        # Track page load
        self.page().loadFinished.connect(self._on_load_finished)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def _on_load_finished(self, ok: bool) -> None:
        """Called when the ECharts dashboard page finishes loading."""
        if ok:
            self._page_loaded = True
            logger.info("DashboardView ECharts page loaded successfully")
        else:
            logger.error("DashboardView ECharts page failed to load")

    # ------------------------------------------------------------------
    # Public API — called by MainWindow
    # ------------------------------------------------------------------
    def update_sst_charts(self, data: dict) -> None:
        """Refresh the SST anomaly time-series chart.

        Args:
            data: Dict that may contain:
                - 'sst': 2D array (current SST grid)
                - 'dates': list of date strings
                - 'anomalies': list of anomaly values
                - 'lats', 'lons': spatial coordinates
        """
        try:
            # Derive anomaly data from the SST grid
            anomalies = data.get("anomalies")
            if anomalies is None:
                sst = data.get("sst")
                if sst is not None:
                    if hasattr(sst, "values"):
                        values = sst.values
                    else:
                        values = np.asarray(sst, dtype=np.float64)
                    # Single-point anomaly: mean SST minus 25°C baseline
                    anomalies = [float(np.nanmean(values) - 25.0)]

            dates = data.get("dates", ["当前"])
            if isinstance(dates, str):
                dates = [dates]
            if isinstance(anomalies, (int, float, np.floating)):
                anomalies = [float(anomalies)]
            elif anomalies is not None and not isinstance(anomalies, list):
                anomalies = [float(a) for a in np.asarray(anomalies).flatten()]

            payload = {
                "dates": list(dates),
                "anomalies": anomalies if anomalies else [],
            }
            self._bridge.update_sst_chart.emit(json.dumps(payload))
            logger.debug("SST chart updated: %d data points", len(payload["anomalies"]))

        except Exception as exc:
            logger.error("Failed to update SST chart: %s", exc)

    def update_nino_chart(self, df: pd.DataFrame) -> None:
        """Refresh the Niño indices multi-line chart.

        Args:
            df: DataFrame with columns:
                'time' (datetime), 'nino34', 'nino3', 'nino4', 'nino12'.
        """
        try:
            dates = []
            if "time" in df.columns:
                dates = pd.to_datetime(df["time"]).dt.strftime("%Y-%m").tolist()

            payload = {
                "dates": dates,
                "nino34": df["nino34"].tolist() if "nino34" in df.columns else [],
                "nino3": df["nino3"].tolist() if "nino3" in df.columns else [],
                "nino4": df["nino4"].tolist() if "nino4" in df.columns else [],
                "nino12": df["nino12"].tolist() if "nino12" in df.columns else [],
            }
            self._bridge.update_nino_chart.emit(json.dumps(payload))
            logger.debug("Niño chart updated: %d months", len(dates))

        except Exception as exc:
            logger.error("Failed to update Niño chart: %s", exc)

    def update_soi_chart(self, soi_data: dict) -> None:
        """Refresh the SOI bar chart.

        Args:
            soi_data: Dict with 'dates' (list[str]) and 'values' (list[float]).
        """
        try:
            payload = {
                "dates": soi_data.get("dates", []),
                "soi_values": [float(v) for v in soi_data.get("values", [])],
            }
            self._bridge.update_soi_chart.emit(json.dumps(payload))
            logger.debug("SOI chart updated: %d months", len(payload["soi_values"]))

        except Exception as exc:
            logger.error("Failed to update SOI chart: %s", exc)

    def update_storm_chart(self, df: pd.DataFrame) -> None:
        """Refresh the storm intensity dual-axis chart.

        Args:
            df: DataFrame with columns 'time', 'wind_kts', 'pressure_hpa'.
        """
        try:
            times = []
            if "time" in df.columns:
                times = pd.to_datetime(df["time"]).dt.strftime("%m-%d %H:%M").tolist()

            payload = {
                "times": times,
                "winds": df["wind_kts"].tolist() if "wind_kts" in df.columns else [],
                "pressures": df["pressure_hpa"].tolist() if "pressure_hpa" in df.columns else [],
            }
            self._bridge.update_storm_chart.emit(json.dumps(payload))
            logger.debug("Storm chart updated: %d time steps", len(times))

        except Exception as exc:
            logger.error("Failed to update storm chart: %s", exc)

    def set_time(self, date_str: str) -> None:
        """Align chart highlights to the selected time step.

        Args:
            date_str: Date string in 'YYYY-MM-DD' format.
        """
        # Time alignment is handled by the data update cycle.
        # This method exists for future time-slider synchronization.
        logger.debug("DashboardView time set to %s (no-op without data reload)", date_str)