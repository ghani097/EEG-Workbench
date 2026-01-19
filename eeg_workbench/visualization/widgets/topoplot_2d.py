"""
2D Topoplot Widget - Scalp topography visualization using standard 10-20 montage.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple

try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    try:
        from PyQt6 import QtWidgets, QtCore, QtGui
    except ImportError:
        from PySide6 import QtWidgets, QtCore, QtGui

from ...processing.electrode_mapping import (
    ElectrodeMapper, ELECTRODE_POS_2D, STANDARD_10_20_NAMES
)


class Topoplot2D(QtWidgets.QWidget):
    """
    2D scalp topography widget with interpolated activity map.

    Features:
    - Automatic channel name to electrode position mapping
    - Cubic interpolation of electrode values
    - Anatomical head outline
    - Electrode position markers
    - Colorbar
    """

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)

        self.setMinimumSize(250, 250)
        self.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Expanding
        )

        # Electrode mapping
        self._mapper = ElectrodeMapper()
        self._channel_names: List[str] = []

        # Data storage
        self._values: np.ndarray = np.array([])
        self._matched_channels: List[str] = []
        self._matched_positions: List[Tuple[float, float]] = []

        # Interpolated image cache
        self._interpolated: Optional[np.ndarray] = None
        self._head_radius = 0.1
        self._vmin = 0.0
        self._vmax = 1.0

        self._setup_colormap()
        self.setStyleSheet("background-color: #1a1a1a;")

    def _setup_colormap(self) -> None:
        """Create jet-like colormap."""
        self._colors = []
        steps = 256

        for i in range(steps):
            t = i / (steps - 1)
            if t < 0.25:
                r, g, b = 0, int(255 * 4 * t), 255
            elif t < 0.5:
                r, g, b = 0, 255, int(255 * (2 - 4 * t))
            elif t < 0.75:
                r, g, b = int(255 * (4 * t - 2)), 255, 0
            else:
                r, g, b = 255, int(255 * (4 - 4 * t)), 0
            self._colors.append(QtGui.QColor(r, g, b))

    def set_channel_names(self, names: List[str]) -> None:
        """
        Set channel names and configure electrode mapping.

        Args:
            names: List of channel names from stream
        """
        self._channel_names = names
        self._mapper.set_channels(names)
        print(f"Topoplot2D: Set {len(names)} channels, mapped {len(self._mapper.matched_channels)}")

    def update_values(self, values) -> None:
        """
        Update topoplot with new per-channel values.

        Args:
            values: Array of values (one per channel)
        """
        # Convert to numpy array
        if hasattr(values, 'numpy'):
            values = values.numpy()
        values = np.asarray(values).flatten()

        if len(values) == 0:
            return

        # Get values for matched electrodes
        channels, vals = self._mapper.get_values_for_electrodes(values)

        if len(channels) < 3:
            # Not enough electrodes to interpolate
            return

        self._matched_channels = channels
        self._values = vals

        # Get positions for matched channels
        self._matched_positions = [
            self._mapper.positions_2d[ch] for ch in channels
        ]

        # Interpolate
        self._interpolate()
        self.update()

    def _interpolate(self) -> None:
        """Create interpolated topomap."""
        if len(self._values) < 3:
            self._interpolated = None
            return

        try:
            from scipy.interpolate import griddata

            # Prepare points and values
            points = np.array(self._matched_positions)
            values = self._values.copy()

            # Store range for colorbar
            self._vmin = float(np.min(values))
            self._vmax = float(np.max(values))

            # Normalize to 0-1
            if self._vmax > self._vmin:
                values_norm = (values - self._vmin) / (self._vmax - self._vmin)
            else:
                values_norm = np.full_like(values, 0.5)

            # Calculate head radius from electrode positions
            max_dist = np.max(np.sqrt(points[:, 0]**2 + points[:, 1]**2))
            self._head_radius = max(max_dist * 1.15, 0.09)  # At least 0.09

            # Create interpolation grid
            res = 80
            x = np.linspace(-self._head_radius, self._head_radius, res)
            y = np.linspace(-self._head_radius, self._head_radius, res)
            grid_x, grid_y = np.meshgrid(x, y)

            # Interpolate
            grid_z = griddata(
                points, values_norm, (grid_x, grid_y),
                method='cubic', fill_value=np.nan
            )

            # Mask outside head circle
            dist = np.sqrt(grid_x**2 + grid_y**2)
            grid_z[dist > self._head_radius * 0.98] = np.nan

            self._interpolated = grid_z

        except Exception as e:
            print(f"Topoplot interpolation error: {e}")
            import traceback
            traceback.print_exc()
            self._interpolated = None

    def _get_color(self, value: float) -> QtGui.QColor:
        """Get color for normalized value (0-1)."""
        if np.isnan(value) or value < 0:
            return QtGui.QColor(0, 0, 0, 0)
        value = min(value, 1.0)
        idx = int(value * (len(self._colors) - 1))
        return self._colors[idx]

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        """Paint the topoplot."""
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        # Calculate drawing area
        margin = 45
        size = min(w - margin, h - margin)
        center_x = w / 2
        center_y = h / 2 - 5
        radius = size / 2 * 0.85

        # Background
        painter.fillRect(event.rect(), QtGui.QColor('#1a1a1a'))

        # Draw interpolated image
        if self._interpolated is not None:
            self._draw_interpolated(painter, center_x, center_y, radius)

        # Draw head outline
        self._draw_head(painter, center_x, center_y, radius)

        # Draw electrodes
        self._draw_electrodes(painter, center_x, center_y, radius)

        # Draw colorbar
        self._draw_colorbar(painter, w, h)

    def _draw_interpolated(
        self,
        painter: QtGui.QPainter,
        cx: float, cy: float, radius: float
    ) -> None:
        """Draw the interpolated activity map."""
        grid = self._interpolated
        h_img, w_img = grid.shape

        image = QtGui.QImage(w_img, h_img, QtGui.QImage.Format_ARGB32)
        image.fill(QtCore.Qt.transparent)

        for i in range(h_img):
            for j in range(w_img):
                val = grid[i, j]
                if not np.isnan(val):
                    color = self._get_color(val)
                    # Flip y-axis (row 0 = top of array = bottom of head)
                    image.setPixelColor(j, h_img - 1 - i, color)

        # Draw scaled to widget
        target = QtCore.QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
        painter.drawImage(target, image)

    def _draw_head(
        self,
        painter: QtGui.QPainter,
        cx: float, cy: float, radius: float
    ) -> None:
        """Draw head outline with nose and ears."""
        pen = QtGui.QPen(QtGui.QColor('#aaaaaa'), 2)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.NoBrush)

        # Head circle
        painter.drawEllipse(
            QtCore.QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
        )

        # Nose (at top, pointing up)
        nose_w = radius * 0.12
        nose_h = radius * 0.12
        painter.drawLine(
            int(cx - nose_w), int(cy - radius),
            int(cx), int(cy - radius - nose_h)
        )
        painter.drawLine(
            int(cx + nose_w), int(cy - radius),
            int(cx), int(cy - radius - nose_h)
        )

        # Left ear
        ear_w = radius * 0.08
        ear_h = radius * 0.18
        painter.drawArc(
            int(cx - radius - ear_w), int(cy - ear_h/2),
            int(ear_w * 2), int(ear_h),
            90 * 16, 180 * 16
        )
        # Right ear
        painter.drawArc(
            int(cx + radius - ear_w), int(cy - ear_h/2),
            int(ear_w * 2), int(ear_h),
            -90 * 16, 180 * 16
        )

    def _draw_electrodes(
        self,
        painter: QtGui.QPainter,
        cx: float, cy: float, radius: float
    ) -> None:
        """Draw electrode markers."""
        if len(self._matched_positions) == 0:
            return

        # Scale factor: electrode coords to pixels
        if self._head_radius > 0:
            scale = radius / self._head_radius
        else:
            scale = radius / 0.1

        for i, (pos, name) in enumerate(zip(self._matched_positions, self._matched_channels)):
            # Convert to screen coordinates (y-flip for screen)
            x = cx + pos[0] * scale
            y = cy - pos[1] * scale

            # Draw dot
            painter.setBrush(QtGui.QBrush(QtGui.QColor('#ffffff')))
            painter.setPen(QtGui.QPen(QtGui.QColor('#000000'), 1))
            painter.drawEllipse(int(x - 3), int(y - 3), 6, 6)

            # Draw label
            painter.setPen(QtGui.QPen(QtGui.QColor('#bbbbbb')))
            font = painter.font()
            font.setPointSize(6)
            painter.setFont(font)
            painter.drawText(
                int(x - 12), int(y + 8), 24, 12,
                QtCore.Qt.AlignCenter, name
            )

    def _draw_colorbar(self, painter: QtGui.QPainter, w: int, h: int) -> None:
        """Draw colorbar on right side."""
        if self._interpolated is None:
            return

        cb_x = w - 30
        cb_y = 30
        cb_w = 12
        cb_h = h - 60

        if cb_h < 20:
            return

        # Gradient
        for i in range(int(cb_h)):
            t = 1.0 - i / cb_h
            color = self._get_color(t)
            painter.setPen(color)
            painter.drawLine(cb_x, cb_y + i, cb_x + cb_w, cb_y + i)

        # Outline
        painter.setPen(QtGui.QPen(QtGui.QColor('#666666'), 1))
        painter.setBrush(QtCore.Qt.NoBrush)
        painter.drawRect(cb_x, cb_y, cb_w, int(cb_h))

        # Labels
        painter.setPen(QtGui.QColor('#ffffff'))
        font = painter.font()
        font.setPointSize(7)
        painter.setFont(font)
        painter.drawText(cb_x - 5, cb_y - 12, 30, 12, QtCore.Qt.AlignCenter, f"{self._vmax:.1f}")
        painter.drawText(cb_x - 5, cb_y + int(cb_h) + 2, 30, 12, QtCore.Qt.AlignCenter, f"{self._vmin:.1f}")

    # Compatibility methods
    def set_data(self, data, channels, positions=None):
        """Compatibility method."""
        self.set_channel_names(channels)
        self.update_values(data)
