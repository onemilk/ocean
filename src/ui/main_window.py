"""MainWindow for the Pacific Ocean Monitor application.

This is the shell that ties together Sidebar, MapView, DashboardView, and
SystemTray.  Full integration wiring happens in Task 14.
"""
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from .dashboard import DashboardView
from .map_view import MapView
from .sidebar import Sidebar
from .tray import SystemTray


class MainWindow(QMainWindow):
    """Application shell for the Pacific Ocean monitoring system."""

    def __init__(self, config, cache_dir: Path, parent=None):
        super().__init__(parent)
        self._config = config
        self._cache_dir = Path(cache_dir)
        self.setWindowTitle("太平洋海洋信息监测预警系统")
        self.setMinimumSize(1024, 680)

        self._setup_menu_bar()
        self._setup_central_widget()
        self._setup_status_bar()
        self._setup_tray()
        self._setup_timer()

    # ------------------------------------------------------------------
    # Menu bar
    # ------------------------------------------------------------------
    def _setup_menu_bar(self) -> None:
        menu_bar: QMenuBar = self.menuBar()

        # ---- 文件 ----
        file_menu = menu_bar.addMenu("文件")

        refresh_action = QAction("刷新\tF5", self)
        refresh_action.setShortcut(QKeySequence(Qt.Key_F5))
        refresh_action.triggered.connect(self._on_refresh)
        file_menu.addAction(refresh_action)

        file_menu.addSeparator()

        exit_action = QAction("退出", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self._on_exit)
        file_menu.addAction(exit_action)

        # ---- 视图 ----
        view_menu = menu_bar.addMenu("视图")

        self._sst_action = QAction("海温地图", self)
        self._sst_action.setCheckable(True)
        self._sst_action.setChecked(True)
        self._sst_action.triggered.connect(
            lambda checked: self.map_view.set_layer_visibility("sst", checked)
        )
        view_menu.addAction(self._sst_action)

        self._enso_action = QAction("ENSO监测", self)
        self._enso_action.setCheckable(True)
        self._enso_action.setChecked(True)
        self._enso_action.triggered.connect(
            lambda checked: self.map_view.set_layer_visibility("enso", checked)
        )
        view_menu.addAction(self._enso_action)

        self._storm_action = QAction("风暴监测", self)
        self._storm_action.setCheckable(True)
        self._storm_action.setChecked(True)
        self._storm_action.triggered.connect(
            lambda checked: self.map_view.set_layer_visibility("storm", checked)
        )
        view_menu.addAction(self._storm_action)

        # ---- 设置 ----
        settings_menu = menu_bar.addMenu("设置")

        threshold_action = QAction("预警阈值", self)
        threshold_action.triggered.connect(self._on_threshold_dialog)
        settings_menu.addAction(threshold_action)

        # ---- 帮助 ----
        help_menu = menu_bar.addMenu("帮助")

        about_action = QAction("关于", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

    # ------------------------------------------------------------------
    # Central widget : Sidebar | (MapView / DashboardView)
    # ------------------------------------------------------------------
    def _setup_central_widget(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Sidebar on the left
        self.sidebar = Sidebar()
        root_layout.addWidget(self.sidebar)

        # Splitter with map on top and dashboard on bottom
        self.splitter = QSplitter(Qt.Vertical)

        self.map_view = MapView()
        self.splitter.addWidget(self.map_view)

        self.dashboard_view = DashboardView()
        self.splitter.addWidget(self.dashboard_view)

        # Give the map more initial space
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)

        root_layout.addWidget(self.splitter, stretch=1)

    # ------------------------------------------------------------------
    # Status bar
    # ------------------------------------------------------------------
    def _setup_status_bar(self) -> None:
        status: QStatusBar = self.statusBar()
        self._status_label = QLabel("就绪")
        status.addWidget(self._status_label)

        self._offline_indicator = QLabel(" ● 在线")
        self._offline_indicator.setStyleSheet("color: green;")
        status.addPermanentWidget(self._offline_indicator)

    # ------------------------------------------------------------------
    # System tray
    # ------------------------------------------------------------------
    def _setup_tray(self) -> None:
        self.tray = SystemTray(self)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    # ------------------------------------------------------------------
    # Background update timer
    # ------------------------------------------------------------------
    def _setup_timer(self) -> None:
        interval_hours = self._config.get("data.update_interval_hours", 6)
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self._on_background_update)
        self._update_timer.start(int(interval_hours * 3600 * 1000))

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------
    def _on_refresh(self) -> None:
        self._status_label.setText("刷新中...")

    def _on_exit(self) -> None:
        self.tray.hide()
        QApplication.instance().quit()

    def _on_about(self) -> None:
        QMessageBox.about(
            self,
            "关于",
            "太平洋海洋信息监测预警系统 v0.1.0\n\n"
            "SST / ENSO / 风暴 监测与预警",
        )

    def _on_threshold_dialog(self) -> None:
        QMessageBox.information(
            self, "预警阈值", "预警阈值设置（将在后续版本中实现）"
        )

    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.DoubleClick:
            self.show()
            self.activateWindow()

    def _on_background_update(self) -> None:
        """Periodic data refresh placeholder."""
        pass

    # ------------------------------------------------------------------
    # Window lifecycle
    # ------------------------------------------------------------------
    def closeEvent(self, event) -> None:
        """Hide to tray instead of closing."""
        if self.tray.isVisible():
            self.hide()
            event.ignore()
        else:
            event.accept()