"""SystemTray stub for Pacific Ocean Monitor.

Full implementation: Task 13.
"""
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QSystemTrayIcon, QMenu


class SystemTray(QSystemTrayIcon):
    """System-tray icon with context menu and notification support."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setIcon(QIcon())
        self.setToolTip("Pacific Ocean Monitor")
        self._menu = QMenu()
        self.setContextMenu(self._menu)

    def show_notification(self, title: str, body: str, level: str = "info") -> None:
        """Display a desktop notification.

        Args:
            title: Notification title.
            body: Notification body text.
            level: One of 'info', 'warning', 'alarm'.
        """
        icon_map = {
            "info": QSystemTrayIcon.Information,
            "warning": QSystemTrayIcon.Warning,
            "alarm": QSystemTrayIcon.Critical,
        }
        icon = icon_map.get(level, QSystemTrayIcon.Information)
        self.showMessage(title, body, icon)