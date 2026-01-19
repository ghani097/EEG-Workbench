#!/usr/bin/env python3
"""
EEG Workbench - Modern Real-time EEG Analysis Application

A modular, dashboard-style EEG viewer with:
- Dockable panel interface (PyQtAds)
- Real-time ASR artifact removal (asrpy)
- 3D head visualization (PyVista)
- Mental workload dashboard

Usage:
    python -m eeg_workbench.main
    # or
    python eeg_workbench/main.py
"""

import sys
import os

# Add parent directory to path for module imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def check_dependencies():
    """Check if required dependencies are available."""
    missing = []

    try:
        from PyQt5 import QtWidgets
    except ImportError:
        missing.append("PyQt5")

    try:
        import numpy
    except ImportError:
        missing.append("numpy")

    try:
        import scipy
    except ImportError:
        missing.append("scipy")

    try:
        import pyqtgraph
    except ImportError:
        missing.append("pyqtgraph")

    try:
        import pylsl
    except ImportError:
        missing.append("pylsl")

    # Optional but recommended
    optional_missing = []

    try:
        import qdarkstyle
    except ImportError:
        optional_missing.append("qdarkstyle")

    try:
        import PyQtAds
    except ImportError:
        optional_missing.append("PyQtAds (will use QDockWidget fallback)")

    try:
        import asrpy
    except ImportError:
        optional_missing.append("asrpy (ASR will be unavailable)")

    try:
        import pyvista
        import pyvistaqt
    except ImportError:
        optional_missing.append("pyvista/pyvistaqt (3D head will be unavailable)")

    if missing:
        print("ERROR: Missing required dependencies:")
        for dep in missing:
            print(f"  - {dep}")
        print("\nPlease install them with:")
        print("  pip install " + " ".join(missing))
        sys.exit(1)

    if optional_missing:
        print("NOTE: Some optional dependencies are missing:")
        for dep in optional_missing:
            print(f"  - {dep}")
        print("")


def main():
    """Main application entry point."""
    # Check dependencies
    check_dependencies()

    # Import after dependency check
    from PyQt5 import QtWidgets, QtCore

    # High DPI support
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    # Create application
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("EEG Workbench")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("EEG Workbench")

    # Apply dark theme
    try:
        import qdarkstyle
        app.setStyleSheet(qdarkstyle.load_stylesheet_pyqt5())
    except ImportError:
        pass  # Use default theme

    # Create and show main window
    from eeg_workbench.ui.main_window import MainWindow

    window = MainWindow()
    window.show()

    # Run event loop
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
