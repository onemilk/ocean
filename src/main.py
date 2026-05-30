import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PacificOceanMonitor")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()