"""Application entry point for the Pacific Ocean Monitor.

Bootstraps the QApplication, loads configuration, sets up logging,
and launches the MainWindow.
"""
import logging
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from .config import SettingsManager
from .ui.main_window import MainWindow


def _setup_logging(log_dir: Path) -> None:
    """Configure logging to both console and a rotating daily log file."""
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(
                log_dir / "app.log", encoding="utf-8", delay=True
            ),
            logging.StreamHandler(sys.stdout),
        ],
    )


def _ensure_directories(base_dir: Path) -> tuple[Path, Path]:
    """Create required directories and return (config_path, cache_dir)."""
    base_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = base_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    config_path = base_dir / "settings.json"
    return config_path, cache_dir


def main() -> int:
    """Application entry point. Returns 0 on success, 1 on failure."""
    # High-DPI support (must be set before QApplication construction)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("PacificOceanMonitor")
    app.setOrganizationName("PacificOceanMonitor")
    # Don't quit when window is hidden to tray
    app.setQuitOnLastWindowClosed(False)

    # Determine paths
    base_dir = Path.home() / ".pacific-ocean-monitor"
    config_path, cache_dir = _ensure_directories(base_dir)

    # Set up logging after directories exist
    _setup_logging(base_dir / "logs")
    logger = logging.getLogger(__name__)
    logger.info("Pacific Ocean Monitor starting...")
    logger.info("Config path: %s", config_path)
    logger.info("Cache dir:  %s", cache_dir)

    # Load configuration
    try:
        config = SettingsManager(config_path)
        logger.info("Configuration loaded (%d top-level keys)", len(config.all))
    except Exception as exc:
        logger.error("Failed to load configuration: %s", exc)
        return 1

    # Create and show main window
    try:
        window = MainWindow(config, cache_dir=cache_dir)
        window.show()
        logger.info("MainWindow displayed successfully")
    except Exception as exc:
        logger.exception("Fatal error creating MainWindow: %s", exc)
        return 1

    exit_code = app.exec()
    logger.info("Application exiting with code %d", exit_code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())