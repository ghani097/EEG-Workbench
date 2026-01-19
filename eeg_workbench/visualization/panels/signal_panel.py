"""
Signal Panel - Container for real-time EEG signal visualization.
"""
import numpy as np
from typing import Optional, List
try:
    from PyQt5 import QtWidgets, QtCore
except ImportError:
    from PySide2 import QtWidgets, QtCore

from ..widgets.signal_plot import SignalPlotWidget
from ...config.themes import DARK_THEME


class ChannelListWidget(QtWidgets.QListWidget):
    """Channel selection list with visibility toggles."""

    channels_changed = QtCore.pyqtSignal(list)  # Emits list of visible channel indices

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSelectionMode(QtWidgets.QAbstractItemView.MultiSelection)
        self.setStyleSheet(f"""
            QListWidget {{
                background-color: {DARK_THEME['surface']};
                color: {DARK_THEME['text']};
                border: 1px solid {DARK_THEME['surface_light']};
                border-radius: 4px;
            }}
            QListWidget::item {{
                padding: 4px;
            }}
            QListWidget::item:selected {{
                background-color: {DARK_THEME['primary']};
                color: {DARK_THEME['background']};
            }}
        """)
        self.itemSelectionChanged.connect(self._on_selection_changed)

    def set_channels(self, channel_names: List[str]):
        """Set the list of channels."""
        self.blockSignals(True)
        self.clear()
        for name in channel_names:
            item = QtWidgets.QListWidgetItem(name)
            self.addItem(item)
            item.setSelected(True)
        self.blockSignals(False)
        self._on_selection_changed()

    def _on_selection_changed(self):
        """Emit signal with selected channel indices."""
        indices = [self.row(item) for item in self.selectedItems()]
        self.channels_changed.emit(sorted(indices))

    def select_all(self):
        """Select all channels."""
        self.selectAll()

    def select_none(self):
        """Deselect all channels."""
        self.clearSelection()


class SignalPanel(QtWidgets.QWidget):
    """
    Signal visualization panel with:
    - Multi-channel EEG trace plot
    - Channel selection sidebar
    - Display controls (scale, timebase)
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Left sidebar - channel list
        sidebar = QtWidgets.QWidget()
        sidebar.setMaximumWidth(150)
        sidebar_layout = QtWidgets.QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(4, 4, 4, 4)
        sidebar_layout.setSpacing(4)

        # Channel list title
        ch_title = QtWidgets.QLabel("Channels")
        ch_title.setStyleSheet(f"color: {DARK_THEME['text']}; font-weight: bold;")
        sidebar_layout.addWidget(ch_title)

        # Select all/none buttons
        btn_layout = QtWidgets.QHBoxLayout()
        self.btn_all = QtWidgets.QPushButton("All")
        self.btn_none = QtWidgets.QPushButton("None")
        self.btn_all.setMaximumWidth(60)
        self.btn_none.setMaximumWidth(60)
        btn_layout.addWidget(self.btn_all)
        btn_layout.addWidget(self.btn_none)
        sidebar_layout.addLayout(btn_layout)

        # Channel list
        self.channel_list = ChannelListWidget()
        sidebar_layout.addWidget(self.channel_list)

        # Scale control
        scale_layout = QtWidgets.QHBoxLayout()
        scale_label = QtWidgets.QLabel("Scale:")
        scale_label.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.scale_spin = QtWidgets.QDoubleSpinBox()
        self.scale_spin.setRange(0.1, 100.0)
        self.scale_spin.setValue(1.0)
        self.scale_spin.setSingleStep(0.1)
        self.scale_spin.setSuffix(" µV")
        scale_layout.addWidget(scale_label)
        scale_layout.addWidget(self.scale_spin)
        sidebar_layout.addLayout(scale_layout)

        layout.addWidget(sidebar)

        # Main signal plot
        self.signal_plot = SignalPlotWidget(parent=self)
        layout.addWidget(self.signal_plot, stretch=1)

        # Connect signals
        self.btn_all.clicked.connect(self.channel_list.select_all)
        self.btn_none.clicked.connect(self.channel_list.select_none)
        self.channel_list.channels_changed.connect(self.signal_plot.set_visible_channels)
        self.scale_spin.valueChanged.connect(self._on_scale_changed)

    def _on_scale_changed(self, value: float):
        """Handle scale change."""
        self.signal_plot.set_scale(value)

    def set_channel_names(self, names: List[str]):
        """Set channel names for the display."""
        self.channel_list.set_channels(names)
        self.signal_plot.set_channel_names(names)

    def update_data(self, data: np.ndarray, sample_rate: float):
        """Update the signal plot with new data."""
        self.signal_plot.update_data(data, sample_rate)
