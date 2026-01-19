"""
Main Toolbar - Application toolbar with stream controls, ASR toggle, and layout management.
"""
from typing import List, Callable, Optional
try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    from PySide2 import QtWidgets, QtCore, QtGui

from ..config.themes import DARK_THEME


class StreamSelector(QtWidgets.QComboBox):
    """Dropdown for selecting LSL streams."""

    stream_selected = QtCore.pyqtSignal(str)  # Emits stream name

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(200)
        self.setPlaceholderText("Select LSL Stream...")
        self.currentTextChanged.connect(self._on_selection)

    def set_streams(self, stream_names: List[str]):
        """Update the list of available streams."""
        current = self.currentText()
        self.blockSignals(True)
        self.clear()
        self.addItems(stream_names)
        # Restore selection if still available
        idx = self.findText(current)
        if idx >= 0:
            self.setCurrentIndex(idx)
        self.blockSignals(False)

    def _on_selection(self, text: str):
        if text:
            self.stream_selected.emit(text)


class ASRIndicator(QtWidgets.QWidget):
    """Visual indicator for ASR status."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state = 'inactive'  # inactive, calibrating, active
        self.setFixedSize(80, 24)
        self.setToolTip("ASR Status")

    def set_state(self, state: str):
        """Set ASR state: 'inactive', 'calibrating', or 'active'."""
        self.state = state
        self.update()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        rect = self.rect().adjusted(2, 2, -2, -2)

        # Background
        bg_color = QtGui.QColor(DARK_THEME['surface'])
        painter.fillRect(rect, bg_color)

        # Status indicator
        indicator_rect = QtCore.QRect(rect.left() + 4, rect.center().y() - 4, 8, 8)

        if self.state == 'active':
            color = QtGui.QColor(DARK_THEME['success'])
            text = "ASR ON"
        elif self.state == 'calibrating':
            color = QtGui.QColor(DARK_THEME['warning'])
            text = "CAL..."
        else:
            color = QtGui.QColor(DARK_THEME['text_disabled'])
            text = "ASR OFF"

        painter.setBrush(color)
        painter.setPen(QtCore.Qt.NoPen)
        painter.drawEllipse(indicator_rect)

        # Text
        painter.setPen(QtGui.QColor(DARK_THEME['text']))
        font = painter.font()
        font.setPointSize(9)
        painter.setFont(font)
        text_rect = rect.adjusted(16, 0, 0, 0)
        painter.drawText(text_rect, QtCore.Qt.AlignVCenter, text)


class MainToolbar(QtWidgets.QToolBar):
    """
    Main application toolbar with:
    - Stream selection dropdown
    - Connect/Disconnect button
    - ASR controls
    - Layout management
    - Settings button
    """

    # Signals
    connect_clicked = QtCore.pyqtSignal()
    disconnect_clicked = QtCore.pyqtSignal()
    refresh_streams_clicked = QtCore.pyqtSignal()
    asr_toggle_clicked = QtCore.pyqtSignal()
    asr_calibrate_clicked = QtCore.pyqtSignal()
    eeg_validate_clicked = QtCore.pyqtSignal()
    settings_clicked = QtCore.pyqtSignal()
    save_layout_clicked = QtCore.pyqtSignal()
    load_layout_clicked = QtCore.pyqtSignal()

    def __init__(self, parent=None):
        super().__init__("Main Toolbar", parent)
        self.setMovable(False)
        self.setIconSize(QtCore.QSize(24, 24))
        self.setup_ui()
        self.is_connected = False

    def setup_ui(self):
        # Stream section
        stream_label = QtWidgets.QLabel("Stream: ")
        stream_label.setStyleSheet(f"color: {DARK_THEME['text']};")
        self.addWidget(stream_label)

        self.stream_selector = StreamSelector()
        self.addWidget(self.stream_selector)

        # Refresh button
        self.refresh_btn = QtWidgets.QToolButton()
        self.refresh_btn.setText("⟳")
        self.refresh_btn.setToolTip("Refresh stream list")
        self.refresh_btn.clicked.connect(self.refresh_streams_clicked)
        self.addWidget(self.refresh_btn)

        # Connect button
        self.connect_btn = QtWidgets.QPushButton("Connect")
        self.connect_btn.setFixedWidth(100)
        self.connect_btn.clicked.connect(self._on_connect_clicked)
        self.connect_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {DARK_THEME['success']};
                color: white;
                border: none;
                padding: 6px 12px;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background-color: {DARK_THEME['primary']};
            }}
        """)
        self.addWidget(self.connect_btn)

        self.addSeparator()

        # ASR section
        asr_label = QtWidgets.QLabel("  ASR: ")
        asr_label.setStyleSheet(f"color: {DARK_THEME['text']};")
        self.addWidget(asr_label)

        self.asr_indicator = ASRIndicator()
        self.addWidget(self.asr_indicator)

        self.asr_toggle_btn = QtWidgets.QToolButton()
        self.asr_toggle_btn.setText("Toggle")
        self.asr_toggle_btn.setToolTip("Toggle ASR on/off")
        self.asr_toggle_btn.clicked.connect(self.asr_toggle_clicked)
        self.addWidget(self.asr_toggle_btn)

        self.asr_calibrate_btn = QtWidgets.QPushButton("Calibrate")
        self.asr_calibrate_btn.setToolTip("Start ASR calibration")
        self.asr_calibrate_btn.clicked.connect(self.asr_calibrate_clicked)
        self.addWidget(self.asr_calibrate_btn)

        self.addSeparator()

        # EEG Validation section
        self.eeg_validate_btn = QtWidgets.QPushButton("Validate EEG")
        self.eeg_validate_btn.setToolTip("Check if data resembles real EEG")
        self.eeg_validate_btn.clicked.connect(self.eeg_validate_clicked)
        self.eeg_validate_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {DARK_THEME['primary']};
                color: white;
                border: none;
                padding: 6px 12px;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background-color: {DARK_THEME['secondary']};
            }}
        """)
        self.addWidget(self.eeg_validate_btn)

        self.addSeparator()

        # Spacer
        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        self.addWidget(spacer)

        # Layout management
        self.layout_btn = QtWidgets.QToolButton()
        self.layout_btn.setText("Layout")
        self.layout_btn.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        layout_menu = QtWidgets.QMenu(self)
        layout_menu.addAction("Save Layout", self.save_layout_clicked.emit)
        layout_menu.addAction("Load Layout", self.load_layout_clicked.emit)
        layout_menu.addSeparator()
        layout_menu.addAction("Reset to Default", self._reset_layout)
        self.layout_btn.setMenu(layout_menu)
        self.addWidget(self.layout_btn)

        # Settings button
        self.settings_btn = QtWidgets.QToolButton()
        self.settings_btn.setText("⚙")
        self.settings_btn.setToolTip("Settings")
        self.settings_btn.clicked.connect(self.settings_clicked)
        self.addWidget(self.settings_btn)

    def _on_connect_clicked(self):
        if self.is_connected:
            self.disconnect_clicked.emit()
        else:
            self.connect_clicked.emit()

    def set_connected(self, connected: bool):
        """Update connection state."""
        self.is_connected = connected
        if connected:
            self.connect_btn.setText("Disconnect")
            self.connect_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {DARK_THEME['error']};
                    color: white;
                    border: none;
                    padding: 6px 12px;
                    border-radius: 4px;
                }}
                QPushButton:hover {{
                    background-color: #ff6b6b;
                }}
            """)
        else:
            self.connect_btn.setText("Connect")
            self.connect_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {DARK_THEME['success']};
                    color: white;
                    border: none;
                    padding: 6px 12px;
                    border-radius: 4px;
                }}
                QPushButton:hover {{
                    background-color: {DARK_THEME['primary']};
                }}
            """)

    def set_streams(self, stream_names: List[str]):
        """Update available streams."""
        self.stream_selector.set_streams(stream_names)

    def set_asr_state(self, state: str):
        """Set ASR indicator state."""
        self.asr_indicator.set_state(state)

    def _reset_layout(self):
        """Reset to default layout."""
        # This should be connected to main window's reset layout method
        pass

    def get_selected_stream(self) -> str:
        """Get currently selected stream name."""
        return self.stream_selector.currentText()
