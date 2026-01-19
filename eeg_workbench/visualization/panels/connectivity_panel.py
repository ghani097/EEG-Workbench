"""
Connectivity Panel - Inter-channel coherence matrix visualization.
"""
import numpy as np
from typing import Optional, List, Dict
try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    from PySide2 import QtWidgets, QtCore, QtGui

from ...config.themes import DARK_THEME, get_colormap


class CoherenceMatrixWidget(QtWidgets.QWidget):
    """Heatmap widget for displaying coherence matrix."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.matrix = None
        self.channel_names = []
        self.colormap = 'viridis'
        self.setMinimumSize(200, 200)

    def set_matrix(self, matrix: np.ndarray, channel_names: List[str] = None):
        """Set the coherence matrix to display."""
        self.matrix = matrix
        if channel_names is not None:
            self.channel_names = channel_names
        self.update()

    def set_colormap(self, name: str):
        """Set the colormap for the heatmap."""
        self.colormap = name
        self.update()

    def paintEvent(self, event):
        if self.matrix is None or self.matrix.size == 0:
            return

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        rect = self.rect()
        n_channels = self.matrix.shape[0]

        # Calculate cell size
        margin_left = 60  # Space for labels
        margin_top = 60
        margin_right = 60  # Space for colorbar
        margin_bottom = 10

        plot_width = rect.width() - margin_left - margin_right
        plot_height = rect.height() - margin_top - margin_bottom
        cell_width = plot_width / n_channels
        cell_height = plot_height / n_channels

        # Get colormap colors
        cmap = get_colormap(self.colormap)

        # Draw matrix cells
        for i in range(n_channels):
            for j in range(n_channels):
                value = self.matrix[i, j]
                # Clamp value to [0, 1]
                value = max(0.0, min(1.0, value))

                # Get color from colormap
                color_idx = int(value * (len(cmap) - 1))
                color = QtGui.QColor(cmap[color_idx])

                x = margin_left + j * cell_width
                y = margin_top + i * cell_height

                painter.fillRect(
                    int(x), int(y),
                    int(cell_width) + 1, int(cell_height) + 1,
                    color
                )

        # Draw grid lines
        pen = QtGui.QPen(QtGui.QColor(DARK_THEME['surface_light']))
        pen.setWidth(1)
        painter.setPen(pen)

        for i in range(n_channels + 1):
            # Vertical lines
            x = margin_left + i * cell_width
            painter.drawLine(int(x), margin_top, int(x), margin_top + int(plot_height))
            # Horizontal lines
            y = margin_top + i * cell_height
            painter.drawLine(margin_left, int(y), margin_left + int(plot_width), int(y))

        # Draw channel labels
        painter.setPen(QtGui.QColor(DARK_THEME['text_secondary']))
        font = painter.font()
        font.setPointSize(8)
        painter.setFont(font)

        for i, name in enumerate(self.channel_names[:n_channels]):
            # Left labels (row)
            y = margin_top + (i + 0.5) * cell_height
            painter.drawText(5, int(y) + 4, name[:6])

            # Top labels (column) - rotated
            painter.save()
            x = margin_left + (i + 0.5) * cell_width
            painter.translate(x, margin_top - 5)
            painter.rotate(-45)
            painter.drawText(0, 0, name[:6])
            painter.restore()

        # Draw colorbar
        colorbar_x = rect.width() - margin_right + 10
        colorbar_width = 20
        colorbar_height = plot_height

        for i in range(int(colorbar_height)):
            value = 1.0 - (i / colorbar_height)
            color_idx = int(value * (len(cmap) - 1))
            color = QtGui.QColor(cmap[color_idx])
            painter.fillRect(
                int(colorbar_x), margin_top + i,
                colorbar_width, 1, color
            )

        # Colorbar outline
        painter.setPen(QtGui.QColor(DARK_THEME['surface_light']))
        painter.drawRect(int(colorbar_x), margin_top, colorbar_width, int(colorbar_height))

        # Colorbar labels
        painter.setPen(QtGui.QColor(DARK_THEME['text']))
        painter.drawText(int(colorbar_x) + colorbar_width + 5, margin_top + 10, "1.0")
        painter.drawText(int(colorbar_x) + colorbar_width + 5, margin_top + int(colorbar_height), "0.0")


class ConnectivityPanel(QtWidgets.QWidget):
    """
    Connectivity panel with:
    - Coherence matrix heatmap
    - Band selector
    - Colormap selector
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.channel_names = []
        self.setup_ui()

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Title
        title = QtWidgets.QLabel("Alpha Coherence")
        title.setStyleSheet(f"""
            font-size: 14px;
            font-weight: bold;
            color: {DARK_THEME['text']};
        """)
        layout.addWidget(title)

        # Controls row
        controls = QtWidgets.QHBoxLayout()

        # Band selector
        band_label = QtWidgets.QLabel("Band:")
        band_label.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.band_combo = QtWidgets.QComboBox()
        self.band_combo.addItems(['Alpha (8-12 Hz)', 'Theta (4-8 Hz)', 'Beta (12-30 Hz)', 'Gamma (30-50 Hz)'])
        controls.addWidget(band_label)
        controls.addWidget(self.band_combo)

        controls.addStretch()

        # Colormap selector
        cmap_label = QtWidgets.QLabel("Colors:")
        cmap_label.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.cmap_combo = QtWidgets.QComboBox()
        self.cmap_combo.addItems(['viridis', 'plasma', 'jet', 'coolwarm'])
        controls.addWidget(cmap_label)
        controls.addWidget(self.cmap_combo)

        layout.addLayout(controls)

        # Coherence matrix widget
        self.matrix_widget = CoherenceMatrixWidget(self)
        layout.addWidget(self.matrix_widget, stretch=1)

        # Connect signals
        self.cmap_combo.currentTextChanged.connect(self.matrix_widget.set_colormap)

    def set_channel_names(self, names: List[str]):
        """Set channel names for the matrix labels."""
        self.channel_names = names

    def update_matrix(self, matrix: np.ndarray):
        """Update the coherence matrix display."""
        self.matrix_widget.set_matrix(matrix, self.channel_names)
