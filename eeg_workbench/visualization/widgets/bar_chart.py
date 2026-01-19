"""
Bar Chart Widget - Frequency band power visualization.
"""

import numpy as np
from typing import Optional, Dict, List

try:
    from PyQt5 import QtWidgets, QtCore
except ImportError:
    try:
        from PyQt6 import QtWidgets, QtCore
    except ImportError:
        from PySide6 import QtWidgets, QtCore

import pyqtgraph as pg

from ...config.settings import FREQ_BANDS
from ...config.themes import EEG_COLORS


class BandPowerChart(QtWidgets.QWidget):
    """
    Bar chart for frequency band power visualization.

    Features:
    - Color-coded bars for each band
    - Auto-scaling
    - Optional relative power mode
    """

    BAND_COLORS = {
        'Delta': EEG_COLORS['delta'],
        'Theta': EEG_COLORS['theta'],
        'Alpha': EEG_COLORS['alpha'],
        'Beta': EEG_COLORS['beta'],
        'Gamma': EEG_COLORS['gamma'],
    }

    def __init__(
        self,
        parent: Optional[QtWidgets.QWidget] = None,
        relative: bool = False
    ):
        super().__init__(parent)

        self._relative = relative
        self._band_names = list(FREQ_BANDS.keys())
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Set up the UI components."""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Create plot widget
        self.plot = pg.PlotWidget(background='#1a1a1a')
        self.plot.showGrid(x=False, y=True, alpha=0.2)
        self.plot.setMouseEnabled(x=False, y=False)

        # Configure axes
        x_axis = self.plot.getAxis('bottom')
        x_axis.setTicks([[(i, name) for i, name in enumerate(self._band_names)]])
        x_axis.setPen('#666666')

        y_axis = self.plot.getAxis('left')
        y_axis.setPen('#666666')
        y_axis.setLabel('Power' if not self._relative else 'Relative Power')

        layout.addWidget(self.plot)

        # Create bar graph item
        x_pos = np.arange(len(self._band_names))
        self._bar_item = pg.BarGraphItem(
            x=x_pos,
            height=np.zeros(len(self._band_names)),
            width=0.6,
            brush='#4ECDC4'
        )
        self.plot.addItem(self._bar_item)

    def update_data(self, band_powers: Dict[str, float]) -> None:
        """
        Update bar chart with new band powers.

        Args:
            band_powers: Dict mapping band names to power values
        """
        self.update_powers(band_powers)

    def update_powers(self, band_powers: Dict[str, float]) -> None:
        """
        Update bar chart with new band powers.

        Args:
            band_powers: Dict mapping band names to power values
        """
        heights = []
        brushes = []

        for band_name in self._band_names:
            power = band_powers.get(band_name, 0)
            heights.append(power)

            # Get color for this band
            color = self.BAND_COLORS.get(band_name, '#ffffff')
            brushes.append(pg.mkBrush(color))

        heights = np.array(heights)

        # Convert to relative if needed
        if self._relative:
            total = heights.sum()
            if total > 0:
                heights = heights / total

        # Update bar graph
        x_pos = np.arange(len(self._band_names))
        self._bar_item.setOpts(x=x_pos, height=heights, brushes=brushes)

        # Auto-scale Y axis
        if heights.max() > 0:
            self.plot.setYRange(0, heights.max() * 1.15)

    def set_relative_mode(self, relative: bool) -> None:
        """Set relative power mode."""
        self._relative = relative
        y_axis = self.plot.getAxis('left')
        y_axis.setLabel('Power' if not self._relative else 'Relative Power')


class BrainRegionChart(QtWidgets.QWidget):
    """
    Grouped bar chart for brain region activity.

    Shows activity by frequency band for each brain region.
    """

    REGION_COLORS = {
        'Frontal': '#FF6B6B',
        'Central': '#4ECDC4',
        'Parietal': '#45B7D1',
    }

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)

        self._regions = ['Frontal', 'Central', 'Parietal']
        self._band_names = list(FREQ_BANDS.keys())
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Set up the UI components."""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        self._region_charts = {}

        for region in self._regions:
            # Region label
            label = QtWidgets.QLabel(region)
            label.setStyleSheet(
                f"color: {self.REGION_COLORS[region]}; "
                "font-weight: bold; font-size: 10pt;"
            )
            layout.addWidget(label)

            # Mini bar chart for this region
            chart = pg.PlotWidget(background='#1a1a1a')
            chart.setMaximumHeight(60)
            chart.showGrid(x=False, y=True, alpha=0.2)
            chart.setMouseEnabled(x=False, y=False)
            chart.hideAxis('bottom')
            chart.hideAxis('left')

            # Create bars
            x_pos = np.arange(len(self._band_names))
            bars = pg.BarGraphItem(
                x=x_pos,
                height=np.zeros(len(self._band_names)),
                width=0.6,
                brush=self.REGION_COLORS[region]
            )
            chart.addItem(bars)

            self._region_charts[region] = {'widget': chart, 'bars': bars}
            layout.addWidget(chart)

        layout.addStretch()

    def update_data(self, region_data: Dict[str, Dict[str, float]]) -> None:
        """
        Update region charts.

        Args:
            region_data: Dict mapping region name to band power dict
        """
        for region in self._regions:
            if region not in region_data:
                continue

            powers = region_data[region]
            heights = [powers.get(band, 0) for band in self._band_names]
            heights = np.array(heights)

            chart_info = self._region_charts[region]
            x_pos = np.arange(len(self._band_names))
            chart_info['bars'].setOpts(x=x_pos, height=heights)

            # Auto-scale
            if heights.max() > 0:
                chart_info['widget'].setYRange(0, heights.max() * 1.15)
