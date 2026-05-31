"""Sidebar widget — layer visibility controls and time navigation.

Provides checkboxes for toggling map overlay layers, a time slider
for temporal navigation, and status indicators for ENSO/alert state.
"""
from datetime import datetime, timedelta

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)


class Sidebar(QWidget):
    """Navigation sidebar for layer visibility and time selection.

    Signals:
        layer_changed(str, bool): Emitted when a layer checkbox is toggled.
            Layer names: 'sst', 'anomaly', 'enso', 'storm', 'cone'.
        time_changed(str): Emitted when the time slider value changes.
            Carries a 'YYYY-MM-DD' date string.
        refresh_requested(): Emitted when the refresh button is clicked.
    """

    layer_changed = Signal(str, bool)
    time_changed = Signal(str)
    refresh_requested = Signal()

    # Layer definitions: (key, emoji_label, default_checked)
    LAYERS = [
        ("sst", "🌡️ 海温热力图", True),
        ("anomaly", "📊 温度距平", False),
        ("enso", "📈 ENSO 标注", False),
        ("storm", "🌀 风暴路径", True),
        ("cone", "🔺 概率扇形", False),
    ]

    def __init__(self, config=None, parent=None) -> None:
        super().__init__(parent)
        self._config = config
        self.setFixedWidth(240)
        self.setStyleSheet("""
            QWidget {
                background: #16213e; color: #e0e0e0;
                font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
            }
            QGroupBox {
                color: #7bed9f; font-weight: bold; font-size: 13px;
                border: 1px solid #2a2a4a; border-radius: 6px;
                margin-top: 12px; padding-top: 18px;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 10px; padding: 0 6px;
            }
            QCheckBox {
                color: #ccc; spacing: 8px; font-size: 13px;
                padding: 2px 0;
            }
            QCheckBox::indicator {
                width: 16px; height: 16px;
            }
            QCheckBox::indicator:checked {
                background: #7bed9f; border: 2px solid #7bed9f; border-radius: 3px;
            }
            QSlider::groove:horizontal {
                border: 1px solid #333; height: 6px;
                background: #0f3460; border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #7bed9f; width: 14px; height: 14px;
                margin: -5px 0; border-radius: 7px;
            }
            QSlider::sub-page:horizontal {
                background: #1a508b; border-radius: 3px;
            }
            QPushButton {
                background: #0f3460; color: white; border: none;
                padding: 8px; border-radius: 4px; font-size: 13px;
            }
            QPushButton:hover { background: #1a508b; }
            QPushButton:pressed { background: #0a2540; }
        """)
        self._setup_ui()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # --- Title ---
        title = QLabel("🌊 控制面板")
        title.setStyleSheet("font-size: 17px; font-weight: bold; color: #7bed9f;")
        layout.addWidget(title)

        # --- Layer Controls ---
        layer_group = QGroupBox("图层控制")
        layer_layout = QVBoxLayout(layer_group)
        layer_layout.setSpacing(4)

        self._layer_checkboxes: dict[str, QCheckBox] = {}
        for key, label, default in self.LAYERS:
            cb = QCheckBox(label)
            cb.setChecked(default)
            cb.toggled.connect(lambda checked, k=key: self.layer_changed.emit(k, bool(checked)))
            self._layer_checkboxes[key] = cb
            layer_layout.addWidget(cb)

        layout.addWidget(layer_group)

        # --- Time Slider ---
        time_group = QGroupBox("时间轴")
        time_layout = QVBoxLayout(time_group)

        self._time_label = QLabel("今天")
        self._time_label.setAlignment(Qt.AlignCenter)
        self._time_label.setStyleSheet("color: #aaa; font-size: 12px;")
        time_layout.addWidget(self._time_label)

        self._time_slider = QSlider(Qt.Horizontal)
        self._time_slider.setMinimum(-30)
        self._time_slider.setMaximum(0)
        self._time_slider.setValue(0)
        self._time_slider.setTickInterval(7)
        self._time_slider.setTickPosition(QSlider.TicksBelow)
        self._time_slider.valueChanged.connect(self._on_slider_changed)
        time_layout.addWidget(self._time_slider)

        # Min/Max labels under slider
        range_layout = QHBoxLayout()
        min_lbl = QLabel("-30天")
        min_lbl.setStyleSheet("color: #666; font-size: 10px;")
        max_lbl = QLabel("今天")
        max_lbl.setStyleSheet("color: #666; font-size: 10px;")
        max_lbl.setAlignment(Qt.AlignRight)
        range_layout.addWidget(min_lbl)
        range_layout.addStretch()
        range_layout.addWidget(max_lbl)
        time_layout.addLayout(range_layout)

        layout.addWidget(time_group)

        # --- Quick Actions ---
        self._refresh_btn = QPushButton("🔄 刷新数据")
        self._refresh_btn.clicked.connect(self.refresh_requested.emit)
        layout.addWidget(self._refresh_btn)

        layout.addStretch()

        # --- ENSO Status Indicator ---
        enso_frame = QFrame()
        enso_frame.setStyleSheet(
            "QFrame { background: #0f3460; border-radius: 6px; padding: 10px; }"
        )
        enso_layout = QVBoxLayout(enso_frame)
        enso_layout.setContentsMargins(10, 8, 10, 8)
        enso_layout.setSpacing(4)

        enso_title = QLabel("ENSO 状态")
        enso_title.setStyleSheet("color: #7bed9f; font-weight: bold; font-size: 12px;")
        enso_layout.addWidget(enso_title)

        self._enso_state_label = QLabel("监测中...")
        self._enso_state_label.setStyleSheet("color: #aaa; font-size: 12px;")
        enso_layout.addWidget(self._enso_state_label)

        # Alert level indicator
        self._alert_indicator = QLabel("⚪ 无预警")
        self._alert_indicator.setStyleSheet("color: #888; font-size: 12px;")
        enso_layout.addWidget(self._alert_indicator)

        layout.addWidget(enso_frame)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------
    def _on_slider_changed(self, value: int) -> None:
        """Convert slider offset to a date string and emit."""
        target_date = datetime.now() + timedelta(days=value)
        date_str = target_date.strftime("%Y-%m-%d")

        if value == 0:
            self._time_label.setText("今天")
        elif value == -1:
            self._time_label.setText("昨天")
        else:
            self._time_label.setText(f"{-value}天前 ({date_str})")

        self.time_changed.emit(date_str)

    # ------------------------------------------------------------------
    # Public API — called by MainWindow
    # ------------------------------------------------------------------
    def set_layer_visible(self, name: str, visible: bool) -> None:
        """Programmatically set a layer checkbox state.

        Args:
            name: Layer key (e.g. 'sst', 'enso', 'storm').
            visible: True to check, False to uncheck.
        """
        cb = self._layer_checkboxes.get(name)
        if cb is not None:
            cb.blockSignals(True)
            cb.setChecked(visible)
            cb.blockSignals(False)

    def set_enso_state(self, state: str, confidence: float = 0.0) -> None:
        """Update the ENSO status display.

        Args:
            state: One of 'el_nino', 'la_nina', 'neutral'.
            confidence: Confidence value 0.0–1.0.
        """
        labels = {
            "el_nino": "🔴 厄尔尼诺",
            "la_nina": "🔵 拉尼娜",
            "neutral": "⚪ 中性",
        }
        label = labels.get(state, f"❓ {state}")
        if confidence > 0:
            label += f" ({confidence:.0%})"
        self._enso_state_label.setText(label)

    def set_alert_level(self, level: str) -> None:
        """Update the alert level indicator.

        Args:
            level: One of 'none', 'attention', 'warning', 'alarm'.
        """
        indicators = {
            "none": ("⚪ 无预警", "#888"),
            "attention": ("🟡 关注", "#f1c40f"),
            "warning": ("🟠 预警", "#e67e22"),
            "alarm": ("🔴 警报", "#e74c3c"),
        }
        text, color = indicators.get(level, ("⚪ 未知", "#888"))
        self._alert_indicator.setText(text)
        self._alert_indicator.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: bold;")

    def set_status(self, text: str, is_error: bool = False) -> None:
        """Show a status message in the ENSO panel area.

        Args:
            text: Status message.
            is_error: If True, display in red.
        """
        color = "#e74c3c" if is_error else "#7bed9f"
        self._enso_state_label.setText(text)
        self._enso_state_label.setStyleSheet(f"color: {color}; font-size: 12px;")