"""DashboardView widget stub for Pacific Ocean Monitor.

Full implementation: Task 12.
"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel


class DashboardView(QWidget):
    """Charts and metrics panel for SST, ENSO, and storm analytics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("DashboardView (stub)"))

    def update_sst_charts(self, data) -> None:
        """Refresh the SST time-series and histogram charts."""
        pass

    def set_time(self, date_str: str) -> None:
        """Align chart highlights to the selected time step."""
        pass

    def update_nino_chart(self, df) -> None:
        """Refresh the Nino index chart with a DataFrame."""
        pass

    def update_storm_chart(self, df) -> None:
        """Refresh the storm track/intensity chart with a DataFrame."""
        pass