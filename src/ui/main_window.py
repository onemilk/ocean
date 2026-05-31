"""MainWindow for the Pacific Ocean Monitor application.

Integrates Sidebar, MapView, DashboardView, and SystemTray into a
cohesive desktop application shell with background data updates.
"""
import logging
from datetime import datetime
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
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from ..data.aggregator import DataAggregator
from .dashboard import DashboardView
from .map_view import MapView
from .sidebar import Sidebar
from .tray import SystemTray

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Application shell for the Pacific Ocean monitoring system."""

    def __init__(self, config, cache_dir: Path, parent=None):
        super().__init__(parent)
        self._config = config
        self._cache_dir = Path(cache_dir)
        self._aggregator = DataAggregator(cache_dir=self._cache_dir)

        self.setWindowTitle("太平洋海洋信息监测预警系统")
        self.setMinimumSize(1024, 680)

        self._setup_menu_bar()
        self._setup_central_widget()
        self._setup_status_bar()
        self._setup_tray()
        self._setup_timer()

        # Initial data load (non-blocking)
        QTimer.singleShot(500, self._on_background_update)

    # ------------------------------------------------------------------
    # Menu bar
    # ------------------------------------------------------------------
    def _setup_menu_bar(self) -> None:
        menu_bar: QMenuBar = self.menuBar()

        # ---- 文件 ----
        file_menu = menu_bar.addMenu("文件(&F)")

        refresh_action = QAction("刷新数据(&R)\tF5", self)
        refresh_action.setShortcut(QKeySequence(Qt.Key_F5))
        refresh_action.triggered.connect(self._on_refresh)
        file_menu.addAction(refresh_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self._on_exit)
        file_menu.addAction(exit_action)

        # ---- 视图 ----
        view_menu = menu_bar.addMenu("视图(&V)")

        self._sst_action = QAction("🌡️ 海温地图", self)
        self._sst_action.setCheckable(True)
        self._sst_action.setChecked(True)
        self._sst_action.triggered.connect(
            lambda checked: self._on_menu_layer_toggle("sst", checked)
        )
        view_menu.addAction(self._sst_action)

        self._anomaly_action = QAction("📊 温度距平", self)
        self._anomaly_action.setCheckable(True)
        self._anomaly_action.setChecked(False)
        self._anomaly_action.triggered.connect(
            lambda checked: self._on_menu_layer_toggle("anomaly", checked)
        )
        view_menu.addAction(self._anomaly_action)

        self._enso_action = QAction("📈 ENSO标注", self)
        self._enso_action.setCheckable(True)
        self._enso_action.setChecked(False)
        self._enso_action.triggered.connect(
            lambda checked: self._on_menu_layer_toggle("enso", checked)
        )
        view_menu.addAction(self._enso_action)

        self._storm_action = QAction("🌀 风暴路径", self)
        self._storm_action.setCheckable(True)
        self._storm_action.setChecked(True)
        self._storm_action.triggered.connect(
            lambda checked: self._on_menu_layer_toggle("storm", checked)
        )
        view_menu.addAction(self._storm_action)

        self._cone_action = QAction("🔺 概率扇形", self)
        self._cone_action.setCheckable(True)
        self._cone_action.setChecked(False)
        self._cone_action.triggered.connect(
            lambda checked: self._on_menu_layer_toggle("cone", checked)
        )
        view_menu.addAction(self._cone_action)

        # ---- 设置 ----
        settings_menu = menu_bar.addMenu("设置(&S)")

        threshold_action = QAction("预警阈值...", self)
        threshold_action.triggered.connect(self._on_threshold_dialog)
        settings_menu.addAction(threshold_action)

        # ---- 帮助 ----
        help_menu = menu_bar.addMenu("帮助(&H)")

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
        self.sidebar = Sidebar(self._config)
        self.sidebar.layer_changed.connect(self._on_sidebar_layer_changed)
        self.sidebar.time_changed.connect(self._on_time_changed)
        self.sidebar.refresh_requested.connect(self._on_refresh)
        root_layout.addWidget(self.sidebar)

        # Splitter with map on top and dashboard on bottom
        self.splitter = QSplitter(Qt.Vertical)

        self.map_view = MapView(self._config)
        self.splitter.addWidget(self.map_view)

        self.dashboard_view = DashboardView(self._config)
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
        self._offline_indicator.setStyleSheet("color: green; font-weight: bold;")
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
        # Convert hours to milliseconds
        self._update_timer.start(int(interval_hours * 3600 * 1000))

    # ------------------------------------------------------------------
    # Slots — Menu → Layer sync
    # ------------------------------------------------------------------
    def _on_menu_layer_toggle(self, name: str, checked: bool) -> None:
        """Handle layer toggle from the View menu.

        Syncs the change to both the MapView and the Sidebar checkbox.
        """
        self.map_view.set_layer_visibility(name, checked)
        self.sidebar.set_layer_visible(name, checked)

    def _on_sidebar_layer_changed(self, name: str, visible: bool) -> None:
        """Handle layer toggle from the Sidebar checkboxes.

        Syncs the change to both the MapView and the corresponding menu action.
        """
        self.map_view.set_layer_visibility(name, visible)
        # Sync menu action
        action_map = {
            "sst": self._sst_action,
            "anomaly": self._anomaly_action,
            "enso": self._enso_action,
            "storm": self._storm_action,
            "cone": self._cone_action,
        }
        action = action_map.get(name)
        if action is not None:
            action.blockSignals(True)
            action.setChecked(visible)
            action.blockSignals(False)

    def _on_time_changed(self, date_str: str) -> None:
        """Handle time slider change from Sidebar."""
        self.map_view.set_time(date_str)
        self.dashboard_view.set_time(date_str)
        self._status_label.setText(f"显示日期: {date_str}")

    # ------------------------------------------------------------------
    # Slots — Actions
    # ------------------------------------------------------------------
    def _on_refresh(self) -> None:
        """Manual refresh triggered by F5, menu, or sidebar button."""
        self._status_label.setText("刷新中...")
        self._on_background_update()
        # Status updated in _on_background_update

    def _on_exit(self) -> None:
        """Graceful exit: hide tray and quit."""
        self.tray.hide()
        QApplication.instance().quit()

    def _on_about(self) -> None:
        """Show About dialog."""
        QMessageBox.about(
            self,
            "关于",
            "太平洋海洋信息监测预警系统 v0.1.0\n\n"
            "面向公众的海洋科普与预警工具。\n\n"
            "数据来源: NOAA OISSTv2, ECMWF ERA5, IBTrACS\n"
            "技术栈: PySide6 + Leaflet + ECharts\n\n"
            "SST / ENSO / 风暴 监测与预警",
        )

    def _on_threshold_dialog(self) -> None:
        """Placeholder for alert threshold configuration."""
        QMessageBox.information(
            self,
            "预警阈值",
            "预警阈值设置（将在后续版本中实现）\n\n"
            "当前阈值:\n"
            "  🟡 关注: Niño 3.4 ≥ 0.5°C 持续 1 个月\n"
            "  🟠 预警: Niño 3.4 ≥ 0.8°C 持续 2 个月\n"
            "  🔴 警报: Niño 3.4 ≥ 1.0°C 持续 3 个月",
        )

    def _on_tray_activated(self, reason) -> None:
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show()
            self.activateWindow()

    # ------------------------------------------------------------------
    # Background data update
    # ------------------------------------------------------------------
    def _on_background_update(self) -> None:
        """Fetch latest data and update all views.

        Runs on a timer and on manual refresh. Handles errors
        gracefully — never crashes, always shows a status.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        data_ok = False

        try:
            # --- SST Data ---
            sst_data = self._aggregator.get_sst(date=today)
            if sst_data is not None:
                self.map_view.update_sst_layer(sst_data)
                self.dashboard_view.update_sst_charts(sst_data)
                data_ok = True
                logger.info("SST data updated for %s", today)
            else:
                logger.warning("No SST data available for %s", today)

            # Mark online/offline
            if data_ok:
                self._offline_indicator.setText(" ● 在线")
                self._offline_indicator.setStyleSheet(
                    "color: green; font-weight: bold;"
                )
                self.map_view.set_offline_mode(False)
                self._status_label.setText(f"就绪 (数据更新: {today})")
                self.sidebar.set_status(f"✅ {today} 数据已更新")
            else:
                self._offline_indicator.setText(" ⚠ 离线模式")
                self._offline_indicator.setStyleSheet(
                    "color: orange; font-weight: bold;"
                )
                self.map_view.set_offline_mode(True)
                self._status_label.setText("就绪 (离线 — 显示缓存数据)")
                self.sidebar.set_status("⚠ 离线模式", is_error=True)

        except Exception as exc:
            logger.error("Background update failed: %s", exc)
            self._offline_indicator.setText(" ⚠ 更新失败")
            self._offline_indicator.setStyleSheet(
                "color: red; font-weight: bold;"
            )
            self._status_label.setText("数据更新错误")
            self.sidebar.set_status(f"❌ 更新失败: {exc}", is_error=True)

    # ------------------------------------------------------------------
    # Window lifecycle
    # ------------------------------------------------------------------
    def closeEvent(self, event) -> None:
        """Hide to tray instead of closing when tray is visible."""
        if self.tray.isVisible():
            self.hide()
            event.ignore()
        else:
            event.accept()