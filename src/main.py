"""Application entry point for the Pacific Ocean Monitor."""
import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from .config import SettingsManager
from .ui.main_window import MainWindow


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _ensure_directories(config_dir: Path, cache_dir: Path) -> None:
    config_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)


def main() -> int:
    _setup_logging()
    logger = logging.getLogger(__name__)

    app = QApplication(sys.argv)
    app.setApplicationName("PacificOceanMonitor")
    app.setOrganizationName("PacificOceanMonitor")
    app.setQuitOnLastWindowClosed(False)

    # Determine paths (use user's AppData on Windows for persistence)
    base_dir = Path.home() / ".pacific-ocean-monitor"
    config_path = base_dir / "settings.json"
    cache_dir = base_dir / "cache"

    _ensure_directories(base_dir, cache_dir)

    config = SettingsManager(config_path)
    logger.info("Configuration loaded from %s", config_path)

    try:
        window = MainWindow(config, cache_dir=cache_dir)
        window.show()
        logger.info("MainWindow displayed")
    except Exception as exc:
        logger.exception("Failed to create MainWindow: %s", exc)
        return 1

    exit_code = app.exec()
    logger.info("Application exiting with code %d", exit_code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())