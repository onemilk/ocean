"""MapView widget — Leaflet interactive map embedded in QWebEngineView.

Provides SST heatmap, storm tracks, ENSO markers, and forecast cone
layers via a Python-JavaScript bridge (QWebChannel).
"""
import json
import logging
import sys
from pathlib import Path
from typing import Optional

import numpy as np
from PySide6.QtCore import QObject, Signal, Slot, QUrl
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView

logger = logging.getLogger(__name__)


def _resource_path(filename: str) -> Path:
    """Resolve a resource file path, supporting both dev and PyInstaller frozen modes."""
    if getattr(sys, "frozen", False):
        # Running in a PyInstaller bundle
        base = Path(sys._MEIPASS) / "src" / "ui" / "resources"
    else:
        base = Path(__file__).parent / "resources"
    return base / filename


class MapBridge(QObject):
    """Python ↔ JavaScript bridge for Leaflet map communication.

    Signals are connected to corresponding JS slots in map.js
    via QWebChannel. Each signal carries a JSON-encoded payload.
    """

    # Data layer signals
    update_sst = Signal(str)
    update_anomaly = Signal(str)
    update_storm_track = Signal(str)
    update_storm_cone = Signal(str)
    update_enso_markers = Signal(str)

    # Control signals
    show_offline_badge = Signal(bool)
    set_layer_visible = Signal(str, bool)
    fly_to = Signal(float, float, float)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)


class MapView(QWebEngineView):
    """Interactive Leaflet map for SST, ENSO, and storm visualization.

    Embeds a Leaflet.js map via QWebEngineView and communicates
    with JavaScript through a QWebChannel bridge.
    """

    def __init__(self, config=None, parent=None) -> None:
        super().__init__(parent)
        self._config = config

        # Set up QWebChannel bridge
        self._bridge = MapBridge(self)
        self._channel = QWebChannel(self)
        self._channel.registerObject("bridge", self._bridge)
        self.page().setWebChannel(self._channel)

        # Load the Leaflet HTML page (works in both dev and frozen modes)
        map_html = _resource_path("map.html")
        resolved = map_html.resolve()
        if not resolved.exists():
            logger.error("Map HTML not found at %s", resolved)
        self.setUrl(QUrl.fromLocalFile(str(resolved)))

        # Track loaded state
        self._page_loaded = False
        self.page().loadFinished.connect(self._on_load_finished)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def _on_load_finished(self, ok: bool) -> None:
        """Called when the Leaflet page finishes loading."""
        if ok:
            self._page_loaded = True
            logger.info("MapView Leaflet page loaded successfully")
        else:
            logger.error("MapView Leaflet page failed to load")

    # ------------------------------------------------------------------
    # Public API — called by MainWindow
    # ------------------------------------------------------------------
    def set_layer_visibility(self, name: str, visible: bool) -> None:
        """Show or hide a named overlay layer.

        Args:
            name: One of 'sst', 'enso', 'storm', 'cone', 'anomaly'.
            visible: True to show, False to hide.
        """
        # Map MainWindow layer names to JS layer names
        name_map = {
            "sst": "sst",
            "enso": "enso",
            "storm": "storm",
            "cone": "cone",
            "anomaly": "anomaly",
        }
        js_name = name_map.get(name, name)
        self._bridge.set_layer_visible.emit(js_name, visible)

    def set_time(self, date_str: str) -> None:
        """Update the map to display data for the given date.

        Args:
            date_str: Date string in 'YYYY-MM-DD' format.
        """
        # Time-based data reload is triggered by MainWindow's background
        # update cycle. This method exists for future time-slider support.
        logger.debug("MapView time set to %s (no-op without data reload)", date_str)

    def update_sst_layer(self, data: dict) -> None:
        """Refresh the SST heatmap layer with new grid data.

        Args:
            data: Dict with keys 'sst' (2D array), 'lats' (1D), 'lons' (1D).
        """
        try:
            sst = data.get("sst")
            lats = data.get("lats")
            lons = data.get("lons")

            if sst is None:
                logger.warning("update_sst_layer: no 'sst' key in data")
                return

            # Handle xarray DataArray, numpy array, or list
            if hasattr(sst, "values"):
                values = sst.values
            else:
                values = np.asarray(sst, dtype=np.float64)

            # Handle NaN
            min_val = float(np.nanmin(values)) if np.any(~np.isnan(values)) else 0.0
            max_val = float(np.nanmax(values)) if np.any(~np.isnan(values)) else 30.0
            if max_val == min_val:
                max_val = min_val + 1.0

            payload = {
                "lats": lats.tolist() if hasattr(lats, "tolist") else list(lats),
                "lons": lons.tolist() if hasattr(lons, "tolist") else list(lons),
                "values": values.tolist(),
                "min_val": min_val,
                "max_val": max_val,
            }
            self._bridge.update_sst.emit(json.dumps(payload))
            logger.debug("SST layer updated: %d x %d grid, range [%.1f, %.1f]",
                         values.shape[0], values.shape[1], min_val, max_val)

        except Exception as exc:
            logger.error("Failed to update SST layer: %s", exc)

    def update_anomaly_layer(self, anomaly: np.ndarray, lats, lons) -> None:
        """Refresh the SST anomaly heatmap layer.

        Args:
            anomaly: 2D array of SST anomalies.
            lats: 1D array of latitude values.
            lons: 1D array of longitude values.
        """
        try:
            values = np.asarray(anomaly, dtype=np.float64)
            payload = {
                "lats": lats.tolist() if hasattr(lats, "tolist") else list(lats),
                "lons": lons.tolist() if hasattr(lons, "tolist") else list(lons),
                "values": values.tolist(),
            }
            self._bridge.update_anomaly.emit(json.dumps(payload))
        except Exception as exc:
            logger.error("Failed to update anomaly layer: %s", exc)

    def update_storm_track(
        self,
        points: list,
        name: str = "",
        category: str = "",
        color: str = "#ff6600",
        labels: Optional[list] = None,
    ) -> None:
        """Draw a storm track on the map.

        Args:
            points: List of dicts with 'lat' and 'lon' keys.
            name: Storm name for popup display.
            category: Storm category label.
            color: CSS color for the track line and markers.
            labels: Optional list of label strings for each point.
        """
        try:
            payload = {
                "points": points,
                "name": name,
                "category": category,
                "color": color,
                "labels": labels or [],
            }
            self._bridge.update_storm_track.emit(json.dumps(payload))
        except Exception as exc:
            logger.error("Failed to update storm track: %s", exc)

    def update_storm_cone(
        self, centers: list, radii_km: list
    ) -> None:
        """Draw the forecast cone of uncertainty.

        Args:
            centers: List of dicts with 'lat' and 'lon' keys.
            radii_km: List of radii in kilometers for each center.
        """
        try:
            payload = {
                "centers": centers,
                "radii": radii_km,
            }
            self._bridge.update_storm_cone.emit(json.dumps(payload))
        except Exception as exc:
            logger.error("Failed to update storm cone: %s", exc)

    def update_enso_markers(self, markers: list) -> None:
        """Place ENSO monitoring markers on the map.

        Args:
            markers: List of dicts with keys:
                'lat', 'lon', 'label', 'detail' (optional),
                'color' (optional), 'radius' (optional).
        """
        try:
            payload = {"markers": markers}
            self._bridge.update_enso_markers.emit(json.dumps(payload))
        except Exception as exc:
            logger.error("Failed to update ENSO markers: %s", exc)

    def set_offline_mode(self, offline: bool) -> None:
        """Toggle the offline badge overlay.

        Args:
            offline: True to show offline indicator, False to hide.
        """
        self._bridge.show_offline_badge.emit(offline)

    def fly_to(self, lat: float, lon: float, zoom: float = 4.0) -> None:
        """Animate the map to a new center and zoom level.

        Args:
            lat: Target latitude.
            lon: Target longitude.
            zoom: Target zoom level (default 4).
        """
        self._bridge.fly_to.emit(lat, lon, zoom)