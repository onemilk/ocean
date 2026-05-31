"""SystemTray icon with context menu and desktop notifications.

Provides a Windows system-tray icon for the Pacific Ocean Monitor
application with show/hide, notification dispatch, and quit actions.
"""
import logging

from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QFont
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

logger = logging.getLogger(__name__)

# Alert level → tray icon color and MessageIcon
ALERT_CONFIG = {
    "info": {"color": "#7bed9f", "icon": QSystemTrayIcon.MessageIcon.Information},
    "attention": {"color": "#f1c40f", "icon": QSystemTrayIcon.MessageIcon.Information},
    "warning": {"color": "#e67e22", "icon": QSystemTrayIcon.MessageIcon.Warning},
    "alarm": {"color": "#e74c3c", "icon": QSystemTrayIcon.MessageIcon.Critical},
}


def _make_tray_icon(color: str = "#7bed9f", size: int = 32) -> QIcon:
    """Generate a simple circular tray icon in the given color.

    Falls back to a themed icon if painting fails.
    """
    try:
        pixmap = QPixmap(size, size)
        pixmap.fill(QColor(0, 0, 0, 0))  # transparent
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(color))
        painter.setPen(QColor(0, 0, 0, 0))
        painter.drawEllipse(4, 4, size - 8, size - 8)
        # Draw a small "W" (wave) in the center
        painter.setPen(QColor(22, 33, 62))  # dark navy
        font = QFont("Arial", weight=QFont.Weight.Bold)
        font.setPixelSize(size // 2)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "W")
        painter.end()
        return QIcon(pixmap)
    except Exception:
        return QIcon.fromTheme("weather-clear")


class SystemTray(QSystemTrayIcon):
    """System-tray icon with context menu and notification support.

    Integrates with Windows native notification system for
    ENSO and storm alerts at attention/warning/alarm levels.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._main_window = parent
        self._current_alert_level = "info"

        # Create and set the tray icon
        self._icon = _make_tray_icon(ALERT_CONFIG["info"]["color"])
        self.setIcon(self._icon)
        self.setToolTip("太平洋海洋监测预警系统")

        # Build context menu
        self._menu = QMenu()

        show_action = QAction("📋 显示主窗口", self)
        show_action.triggered.connect(self._show_window)
        self._menu.addAction(show_action)

        self._menu.addSeparator()

        quit_action = QAction("❌ 退出", self)
        quit_action.triggered.connect(self._quit_app)
        self._menu.addAction(quit_action)

        self.setContextMenu(self._menu)
        self.activated.connect(self._on_activated)

        logger.info("SystemTray initialized")

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------
    def _show_window(self) -> None:
        """Restore and raise the main application window."""
        if self._main_window is not None:
            self._main_window.show()
            self._main_window.raise_()
            self._main_window.activateWindow()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """Handle tray icon activation (click/double-click)."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_window()
        elif reason == QSystemTrayIcon.ActivationReason.Trigger:
            # Single click — could show a mini popup in future
            pass

    def _quit_app(self) -> None:
        """Hide tray icon and quit the application."""
        self.hide()
        QApplication.instance().quit()

    # ------------------------------------------------------------------
    # Public API — called by MainWindow / AlertManager
    # ------------------------------------------------------------------
    def show_notification(
        self,
        title: str,
        body: str,
        level: str = "info",
        duration_ms: int = 8000,
    ) -> None:
        """Display a desktop notification (Windows Toast).

        Args:
            title: Notification title (e.g. "厄尔尼诺警报").
            body: Notification body text with details.
            level: One of 'info', 'attention', 'warning', 'alarm'.
            duration_ms: How long the notification stays visible.
        """
        config = ALERT_CONFIG.get(level, ALERT_CONFIG["info"])
        icon = config["icon"]

        try:
            self.showMessage(title, body, icon, duration_ms)
            logger.info(
                "Notification sent: level=%s title=%s", level, title
            )
        except Exception as exc:
            logger.error("Failed to show notification: %s", exc)

    def set_alert_icon(self, level: str) -> None:
        """Update the tray icon color to reflect current alert level.

        Args:
            level: One of 'info', 'attention', 'warning', 'alarm'.
        """
        config = ALERT_CONFIG.get(level, ALERT_CONFIG["info"])
        if level != self._current_alert_level:
            self._current_alert_level = level
            self._icon = _make_tray_icon(config["color"])
            self.setIcon(self._icon)
            logger.debug("Tray icon updated to level: %s", level)