"""
Dock Manager - Wrapper for PyQtAds advanced docking system.
Falls back to QDockWidget if PyQtAds is not available.
"""
from typing import Dict, Optional, Callable
from enum import Enum
import json
from pathlib import Path

try:
    from PyQt5 import QtWidgets, QtCore
except ImportError:
    from PySide2 import QtWidgets, QtCore

# Try to import PyQtAds, fallback to standard docking
PYQTADS_AVAILABLE = False
ads = None
try:
    import PyQtAds as ads
    # Check if the expected API exists
    if hasattr(ads, 'CDockManager'):
        PYQTADS_AVAILABLE = True
    else:
        PYQTADS_AVAILABLE = False
except ImportError:
    pass
except Exception:
    pass


class DockArea(Enum):
    """Dock areas for panel placement."""
    LEFT = 'left'
    RIGHT = 'right'
    TOP = 'top'
    BOTTOM = 'bottom'
    CENTER = 'center'


class DockManager:
    """
    Manages dockable panels using PyQtAds or fallback QDockWidget.
    Provides a unified API regardless of backend.
    """

    def __init__(self, main_window: QtWidgets.QMainWindow):
        self.main_window = main_window
        self.dock_widgets: Dict[str, QtWidgets.QWidget] = {}
        self.use_pyqtads = PYQTADS_AVAILABLE

        if self.use_pyqtads:
            self._init_pyqtads()
        else:
            self._init_qdockwidget()

    def _init_pyqtads(self):
        """Initialize PyQtAds dock manager."""
        ads.CDockManager.setConfigFlag(ads.CDockManager.OpaqueSplitterResize, True)
        ads.CDockManager.setConfigFlag(ads.CDockManager.FocusHighlighting, True)
        ads.CDockManager.setConfigFlag(ads.CDockManager.DockAreaHasTabsMenuButton, True)
        ads.CDockManager.setConfigFlag(ads.CDockManager.DockAreaHasUndockButton, True)
        self.dock_manager = ads.CDockManager(self.main_window)
        self.dock_areas: Dict[str, ads.CDockAreaWidget] = {}

    def _init_qdockwidget(self):
        """Initialize standard QDockWidget approach."""
        self.dock_manager = None
        self.dock_areas = {}

    def _get_qt_dock_area(self, area: DockArea) -> QtCore.Qt.DockWidgetArea:
        """Convert DockArea to Qt.DockWidgetArea."""
        mapping = {
            DockArea.LEFT: QtCore.Qt.LeftDockWidgetArea,
            DockArea.RIGHT: QtCore.Qt.RightDockWidgetArea,
            DockArea.TOP: QtCore.Qt.TopDockWidgetArea,
            DockArea.BOTTOM: QtCore.Qt.BottomDockWidgetArea,
            DockArea.CENTER: QtCore.Qt.AllDockWidgetAreas,
        }
        return mapping.get(area, QtCore.Qt.RightDockWidgetArea)

    def add_dock_widget(
        self,
        name: str,
        widget: QtWidgets.QWidget,
        area: DockArea = DockArea.RIGHT,
        title: str = None
    ) -> QtWidgets.QWidget:
        """
        Add a dockable widget to the main window.

        Args:
            name: Unique identifier for the dock
            widget: The widget to dock
            area: Where to place the dock
            title: Display title (defaults to name)

        Returns:
            The dock widget container
        """
        title = title or name
        self.dock_widgets[name] = widget

        if self.use_pyqtads:
            return self._add_pyqtads_dock(name, widget, area, title)
        else:
            return self._add_qdock(name, widget, area, title)

    def _add_pyqtads_dock(
        self,
        name: str,
        widget: QtWidgets.QWidget,
        area: DockArea,
        title: str
    ):
        """Add dock using PyQtAds."""
        dock_widget = ads.CDockWidget(title)
        dock_widget.setWidget(widget)
        dock_widget.setObjectName(name)

        # Map area to PyQtAds area
        area_mapping = {
            DockArea.LEFT: ads.LeftDockWidgetArea,
            DockArea.RIGHT: ads.RightDockWidgetArea,
            DockArea.TOP: ads.TopDockWidgetArea,
            DockArea.BOTTOM: ads.BottomDockWidgetArea,
            DockArea.CENTER: ads.CenterDockWidgetArea,
        }
        ads_area = area_mapping.get(area, ads.RightDockWidgetArea)

        # Add to dock manager
        if area.value in self.dock_areas:
            # Add to existing area
            self.dock_manager.addDockWidget(ads_area, dock_widget, self.dock_areas[area.value])
        else:
            # Create new area
            dock_area = self.dock_manager.addDockWidget(ads_area, dock_widget)
            self.dock_areas[area.value] = dock_area

        return dock_widget

    def _add_qdock(
        self,
        name: str,
        widget: QtWidgets.QWidget,
        area: DockArea,
        title: str
    ):
        """Add dock using standard QDockWidget."""
        dock_widget = QtWidgets.QDockWidget(title, self.main_window)
        dock_widget.setWidget(widget)
        dock_widget.setObjectName(name)
        dock_widget.setFeatures(
            QtWidgets.QDockWidget.DockWidgetMovable |
            QtWidgets.QDockWidget.DockWidgetFloatable |
            QtWidgets.QDockWidget.DockWidgetClosable
        )

        qt_area = self._get_qt_dock_area(area)
        self.main_window.addDockWidget(qt_area, dock_widget)

        return dock_widget

    def set_central_widget(self, widget: QtWidgets.QWidget):
        """Set the central widget of the main window."""
        if self.use_pyqtads:
            # In PyQtAds, add as central dock
            dock_widget = ads.CDockWidget("Main View")
            dock_widget.setWidget(widget)
            dock_widget.setFeature(ads.CDockWidget.DockWidgetClosable, False)
            self.dock_manager.setCentralWidget(dock_widget)
        else:
            self.main_window.setCentralWidget(widget)

    def save_layout(self, filepath: Path):
        """Save current layout to file."""
        if self.use_pyqtads:
            state = self.dock_manager.saveState()
            filepath.write_bytes(state)
        else:
            state = self.main_window.saveState()
            filepath.write_bytes(state.data())

    def restore_layout(self, filepath: Path) -> bool:
        """Restore layout from file."""
        try:
            if not filepath.exists():
                return False

            state = filepath.read_bytes()
            if self.use_pyqtads:
                return self.dock_manager.restoreState(state)
            else:
                return self.main_window.restoreState(QtCore.QByteArray(state))
        except Exception as e:
            print(f"Failed to restore layout: {e}")
            return False

    def get_dock_widget(self, name: str) -> Optional[QtWidgets.QWidget]:
        """Get a dock widget by name."""
        return self.dock_widgets.get(name)

    def toggle_dock(self, name: str):
        """Toggle visibility of a dock widget."""
        widget = self.dock_widgets.get(name)
        if widget:
            parent = widget.parent()
            if hasattr(parent, 'toggleView'):
                parent.toggleView()
            elif hasattr(parent, 'setVisible'):
                parent.setVisible(not parent.isVisible())

    def get_view_menu(self) -> QtWidgets.QMenu:
        """Get menu with toggles for all dock widgets."""
        menu = QtWidgets.QMenu("View")

        if self.use_pyqtads:
            for dock in self.dock_manager.dockWidgetsMap().values():
                action = dock.toggleViewAction()
                menu.addAction(action)
        else:
            for name, widget in self.dock_widgets.items():
                parent = widget.parent()
                if isinstance(parent, QtWidgets.QDockWidget):
                    action = parent.toggleViewAction()
                    menu.addAction(action)

        return menu
