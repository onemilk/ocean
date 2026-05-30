"""Tests for MainWindow."""
import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def qapp():
    """Ensure a QApplication instance exists for the test session."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


def test_main_window_creates_without_crash(qapp, tmp_path):
    """MainWindow should instantiate with correct title and remain hidden."""
    from src.ui.main_window import MainWindow
    from src.config import SettingsManager
    config = SettingsManager(tmp_path / "settings.json")
    window = MainWindow(config, cache_dir=tmp_path / "cache")
    assert window.windowTitle() == "太平洋海洋信息监测预警系统"
    assert window.isVisible() is False
    window.close()