"""
Signal Plot Widget - Real-time multi-channel EEG trace display.
"""

import numpy as np
from typing import Optional, List

try:
    from PyQt5 import QtWidgets, QtCore
except ImportError:
    try:
        from PyQt6 import QtWidgets, QtCore
    except ImportError:
        from PySide6 import QtWidgets, QtCore

import pyqtgraph as pg

from ...config.themes import get_trace_color


class SignalPlotWidget(QtWidgets.QWidget):
    """
    Multi-channel signal display widget using pyqtgraph.

    Features:
    - Stacked channel display with auto-offset
    - Per-channel visibility toggle
    - Auto-scaling or manual scale control
    - Event marker overlay
    """

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)

        self._setup_ui()
        self._curves: List[pg.PlotCurveItem] = []
        self._offsets: Optional[np.ndarray] = None
        self._n_channels = 0
        self._channel_names: List[str] = []
        self._visible_channels: Optional[np.ndarray] = None
        self._auto_scale = True
        self._manual_scale = 1.0
        self._collapsed_view = False

    def _setup_ui(self) -> None:
        """Set up the UI components."""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Create plot widget
        self.plot = pg.PlotWidget(background='#1a1a1a')
        self.plot.showGrid(x=False, y=True, alpha=0.2)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.getPlotItem().hideButtons()

        # Axis styling
        self.plot.getAxis('left').setPen('#666666')
        self.plot.getAxis('bottom').setPen('#666666')

        layout.addWidget(self.plot)

    def setup_channels(self, n_channels: int) -> None:
        """
        Initialize plot for given number of channels.

        Args:
            n_channels: Number of channels to display
        """
        self.plot.clear()
        self._curves = []
        self._n_channels = n_channels
        self._visible_channels = np.ones(n_channels, dtype=bool)
        self._offsets = None

        # Create curve for each channel
        for ch in range(n_channels):
            color = get_trace_color(ch)
            curve = self.plot.plot(pen=pg.mkPen(color, width=1))
            self._curves.append(curve)

    def update_data(
        self,
        data: np.ndarray,
        sample_rate: float
    ) -> None:
        """
        Update plot with new data.

        Args:
            data: EEG data (channels x samples)
            sample_rate: Sampling rate for time axis
        """
        if data.shape[0] != self._n_channels or len(self._curves) == 0:
            return

        n_samples = data.shape[1]
        x = np.linspace(-n_samples / sample_rate, 0, n_samples)

        # Calculate offsets for stacking
        if self._offsets is None or self._auto_scale:
            self._calculate_offsets(data)

        # Update each curve
        for ch in range(self._n_channels):
            if self._visible_channels is not None and not self._visible_channels[ch]:
                self._curves[ch].setData([], [])
                continue

            ch_data = data[ch, :]

            if self._collapsed_view:
                offset = 0
            else:
                offset = self._offsets[ch] if self._offsets is not None else ch * 100

            y = ch_data + offset
            self._curves[ch].setData(x, y)

        # Update Y range
        if not self._collapsed_view and self._offsets is not None:
            y_min = self._offsets.min() - 100
            y_max = self._offsets.max() + 100
            self.plot.setYRange(y_min, y_max)

    def _calculate_offsets(self, data: np.ndarray) -> None:
        """Calculate channel offsets for stacking display."""
        if self._collapsed_view:
            self._offsets = np.zeros(self._n_channels)
            return

        # Use IQR-based robust scaling
        visible_mask = self._visible_channels if self._visible_channels is not None else np.ones(self._n_channels, dtype=bool)
        visible_indices = np.where(visible_mask)[0]

        if len(visible_indices) == 0:
            self._offsets = np.zeros(self._n_channels)
            return

        iqrs = []
        for ch in visible_indices:
            ch_data = data[ch, :]
            q25, q75 = np.percentile(ch_data, [25, 75])
            iqr = q75 - q25
            iqrs.append(max(1.0, iqr))

        median_iqr = np.median(iqrs)
        step = 6 * median_iqr * self._manual_scale

        # Calculate offsets (top to bottom)
        self._offsets = np.zeros(self._n_channels)
        visible_count = 0
        for ch in range(self._n_channels):
            if visible_mask[ch]:
                self._offsets[ch] = -visible_count * step
                visible_count += 1
            else:
                self._offsets[ch] = 0

    def set_channel_visibility(self, channel: int, visible: bool) -> None:
        """Set visibility of a specific channel."""
        if self._visible_channels is not None and 0 <= channel < self._n_channels:
            self._visible_channels[channel] = visible
            self._offsets = None  # Force recalculation

    def set_all_channels_visible(self, visible: bool) -> None:
        """Set visibility of all channels."""
        if self._visible_channels is not None:
            self._visible_channels.fill(visible)
            self._offsets = None

    def set_visible_channels(self, indices: list) -> None:
        """Set which channels are visible by index list."""
        if self._visible_channels is not None:
            self._visible_channels.fill(False)
            for idx in indices:
                if 0 <= idx < self._n_channels:
                    self._visible_channels[idx] = True
            self._offsets = None

    def set_channel_names(self, names: list) -> None:
        """Set channel names."""
        self._channel_names = names
        # Recreate curves if channel count changed
        if len(names) != self._n_channels:
            self.setup_channels(len(names))

    def set_scale(self, scale: float) -> None:
        """Set display scale factor."""
        self.set_manual_scale(scale)

    def set_auto_scale(self, enabled: bool) -> None:
        """Enable or disable auto-scaling."""
        self._auto_scale = enabled
        self._offsets = None

    def set_manual_scale(self, scale: float) -> None:
        """Set manual scale factor."""
        self._manual_scale = max(0.1, scale)
        if not self._auto_scale:
            self._offsets = None

    def set_collapsed_view(self, collapsed: bool) -> None:
        """Enable or disable collapsed (overlay) view."""
        self._collapsed_view = collapsed
        self._offsets = None

    def add_event_marker(self, x_pos: float, color: str = '#FFFF00') -> pg.InfiniteLine:
        """Add a vertical event marker line."""
        line = pg.InfiniteLine(pos=x_pos, angle=90, pen=pg.mkPen(color, width=2))
        self.plot.addItem(line)
        return line

    def clear_event_markers(self) -> None:
        """Remove all event markers."""
        items_to_remove = [item for item in self.plot.items() if isinstance(item, pg.InfiniteLine)]
        for item in items_to_remove:
            self.plot.removeItem(item)
