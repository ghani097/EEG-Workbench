"""
Spectrogram Widget - Time-frequency visualization.
"""

import numpy as np
from typing import Optional, List

try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    try:
        from PyQt6 import QtWidgets, QtCore, QtGui
    except ImportError:
        from PySide6 import QtWidgets, QtCore, QtGui

import pyqtgraph as pg


class SpectrogramWidget(QtWidgets.QWidget):
    """
    Time-frequency spectrogram display.

    Features:
    - Short-time FFT based spectrogram
    - Channel selection
    - Frequency range limiting (0-50 Hz)
    - Color mapping
    """

    def __init__(
        self,
        parent: Optional[QtWidgets.QWidget] = None,
        max_freq: float = 50.0
    ):
        super().__init__(parent)

        self._max_freq = max_freq
        self._channels: List[str] = []
        self._selected_channel = 0

        self._setup_ui()

    def _setup_ui(self) -> None:
        """Set up the UI components."""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        # Channel selector
        selector_layout = QtWidgets.QHBoxLayout()
        selector_layout.addWidget(QtWidgets.QLabel("Channel:"))

        self.channel_combo = QtWidgets.QComboBox()
        self.channel_combo.currentIndexChanged.connect(self._on_channel_changed)
        selector_layout.addWidget(self.channel_combo)
        selector_layout.addStretch()

        layout.addLayout(selector_layout)

        # Spectrogram plot
        self.plot = pg.PlotWidget(background='#1a1a1a')
        self.plot.setLabel('left', 'Frequency', 'Hz')
        self.plot.setLabel('bottom', 'Time', 's')
        self.plot.getAxis('left').setPen('#666666')
        self.plot.getAxis('bottom').setPen('#666666')

        # Image item for spectrogram
        self._img = pg.ImageItem()
        self.plot.addItem(self._img)

        # Set up colormap
        colormap = pg.colormap.get('viridis')
        self._img.setColorMap(colormap)

        layout.addWidget(self.plot)

    def set_channels(self, channels: List[str]) -> None:
        """Set available channel names."""
        self._channels = channels
        self.channel_combo.clear()
        self.channel_combo.addItems(channels)

    def _on_channel_changed(self, index: int) -> None:
        """Handle channel selection change."""
        self._selected_channel = index

    def update_data(
        self,
        data: np.ndarray,
        sample_rate: float
    ) -> None:
        """
        Update spectrogram with new data.

        Args:
            data: EEG data (channels x samples)
            sample_rate: Sampling rate in Hz
        """
        if len(self._channels) == 0 or self._selected_channel >= data.shape[0]:
            return

        ch_data = data[self._selected_channel, :]

        if len(ch_data) < 256:
            return

        try:
            from scipy import signal

            # Compute spectrogram
            nperseg = min(256, len(ch_data) // 4)
            noverlap = nperseg // 2

            f, t, Sxx = signal.spectrogram(
                ch_data, sample_rate,
                nperseg=nperseg, noverlap=noverlap
            )

            # Limit frequency range
            freq_mask = f <= self._max_freq
            f = f[freq_mask]
            Sxx = Sxx[freq_mask, :]

            # Convert to dB
            Sxx_db = 10 * np.log10(Sxx + 1e-10)

            # Update image (clear first to handle shape changes)
            self._img.clear()
            self._img.setImage(Sxx_db.T, autoLevels=True)

            # Update axes
            self.plot.setLimits(xMin=0, xMax=t[-1], yMin=0, yMax=f[-1])

            # Scale transform
            tr = QtGui.QTransform()
            tr.scale(t[-1] / Sxx_db.shape[1] if Sxx_db.shape[1] > 0 else 1,
                     f[-1] / Sxx_db.shape[0] if Sxx_db.shape[0] > 0 else 1)
            self._img.setTransform(tr)

        except ImportError:
            pass  # scipy not available
        except Exception:
            pass  # Handle any other errors gracefully

    def set_colormap(self, name: str) -> None:
        """Set colormap for spectrogram."""
        try:
            colormap = pg.colormap.get(name)
            self._img.setColorMap(colormap)
        except Exception:
            pass

    def add_spectrum(self, data: np.ndarray, sample_rate: float = 250.0) -> None:
        """
        Add a spectrum column (called incrementally for real-time display).

        For simplicity, this uses a sliding window approach and calls update_data.

        Args:
            data: Single channel data (1D array)
            sample_rate: Sampling rate in Hz
        """
        # Convert to 2D format if needed
        if data.ndim == 1:
            data = data.reshape(1, -1)

        # Just update with the new data
        if len(self._channels) == 0:
            self._channels = ['Ch1']
            self.channel_combo.addItem('Ch1')

        self.update_data(data, sample_rate)
