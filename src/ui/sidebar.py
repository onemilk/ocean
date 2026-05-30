"""Sidebar widget stub for Pacific Ocean Monitor.

Full implementation: Task 13.
"""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel


class Sidebar(QWidget):
    """Navigation sidebar for layer visibility and time selection."""

    layer_changed = Signal(str, bool)
    time_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(200)
        self.setMaximumWidth(300)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Sidebar (stub)"))
        layout.addStretch()