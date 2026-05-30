"""MapView widget stub for Pacific Ocean Monitor.

Full implementation: Task 11.
"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel


class MapView(QWidget):
    """Interactive map visualization for SST, ENSO, and storm data."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("MapView (stub)"))

    def set_layer_visibility(self, name: str, visible: bool) -> None:
        """Show or hide a named overlay layer."""
        pass

    def set_time(self, date_str: str) -> None:
        """Update the map to display data for the given time."""
        pass

    def update_sst_layer(self, data) -> None:
        """Refresh the SST raster/contour layer with new data."""
        pass

    def set_offline_mode(self, offline: bool) -> None:
        """Toggle offline indicator styling."""
        pass