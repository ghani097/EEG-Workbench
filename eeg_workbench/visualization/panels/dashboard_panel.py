"""
Dashboard Panel - Mental workload metrics display with circular gauges,
band power bars, and trend sparklines.
"""
import numpy as np
from typing import Optional, Dict, List
try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    from PySide2 import QtWidgets, QtCore, QtGui

from ..widgets.metric_gauge import CircularGauge
from ..widgets.bar_chart import BandPowerChart
from ...config.themes import DARK_THEME


class TrendSparkline(QtWidgets.QWidget):
    """Compact sparkline for showing metric trends over time."""

    def __init__(self, parent=None, history_length: int = 60):
        super().__init__(parent)
        self.history_length = history_length
        self.values = []
        self.color = QtGui.QColor(DARK_THEME['primary'])
        self.setMinimumHeight(30)
        self.setMaximumHeight(40)

    def add_value(self, value: float):
        """Add a new value to the trend history."""
        self.values.append(value)
        if len(self.values) > self.history_length:
            self.values.pop(0)
        self.update()

    def set_color(self, color: str):
        """Set the sparkline color."""
        self.color = QtGui.QColor(color)

    def paintEvent(self, event):
        if len(self.values) < 2:
            return

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        rect = self.rect()
        margin = 4
        plot_rect = rect.adjusted(margin, margin, -margin, -margin)

        # Normalize values to plot area
        min_val = min(self.values)
        max_val = max(self.values)
        val_range = max_val - min_val if max_val != min_val else 1.0

        # Create path
        path = QtGui.QPainterPath()
        for i, val in enumerate(self.values):
            x = plot_rect.left() + (i / (len(self.values) - 1)) * plot_rect.width()
            y = plot_rect.bottom() - ((val - min_val) / val_range) * plot_rect.height()
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)

        # Draw sparkline
        pen = QtGui.QPen(self.color)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawPath(path)

        # Draw current value dot
        if self.values:
            last_x = plot_rect.right()
            last_y = plot_rect.bottom() - ((self.values[-1] - min_val) / val_range) * plot_rect.height()
            painter.setBrush(self.color)
            painter.drawEllipse(QtCore.QPointF(last_x, last_y), 4, 4)


class MetricCard(QtWidgets.QFrame):
    """Card widget containing a gauge, label, and sparkline."""

    def __init__(self, name: str, color: str, parent=None):
        super().__init__(parent)
        self.name = name
        self.color = color

        self.setFrameStyle(QtWidgets.QFrame.StyledPanel)
        self.setStyleSheet(f"""
            MetricCard {{
                background-color: {DARK_THEME['surface']};
                border: 1px solid {DARK_THEME['surface_light']};
                border-radius: 8px;
            }}
        """)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # Title
        self.title_label = QtWidgets.QLabel(name)
        self.title_label.setStyleSheet(f"color: {DARK_THEME['text_secondary']}; font-size: 11px;")
        self.title_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.title_label)

        # Circular gauge
        self.gauge = CircularGauge(name, color, parent=self)
        self.gauge.setMinimumSize(100, 100)
        self.gauge.setMaximumSize(150, 150)
        layout.addWidget(self.gauge, alignment=QtCore.Qt.AlignCenter)

        # Value label
        self.value_label = QtWidgets.QLabel("--")
        self.value_label.setStyleSheet(f"color: {color}; font-size: 18px; font-weight: bold;")
        self.value_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.value_label)

        # Sparkline
        self.sparkline = TrendSparkline(self)
        self.sparkline.set_color(color)
        layout.addWidget(self.sparkline)

    def update_value(self, value: float):
        """Update the displayed value."""
        self.gauge.setValue(value)
        self.value_label.setText(f"{value:.2f}")
        self.sparkline.add_value(value)


class DashboardPanel(QtWidgets.QWidget):
    """
    Mental workload dashboard with:
    - Circular gauges for Engagement, Focus, Relaxation
    - Band power bars
    - Trend sparklines
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(280)
        self.setup_ui()

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        # Title
        title = QtWidgets.QLabel("Mental Workload")
        title.setStyleSheet(f"""
            font-size: 14px;
            font-weight: bold;
            color: {DARK_THEME['text']};
            padding: 4px;
        """)
        layout.addWidget(title)

        # Separator
        line = QtWidgets.QFrame()
        line.setFrameShape(QtWidgets.QFrame.HLine)
        line.setStyleSheet(f"background-color: {DARK_THEME['surface_light']};")
        layout.addWidget(line)

        # Metric cards
        self.engagement_card = MetricCard("Engagement", DARK_THEME['engagement'])
        self.focus_card = MetricCard("Focus", DARK_THEME['focus'])
        self.relaxation_card = MetricCard("Relaxation", DARK_THEME['relaxation'])

        layout.addWidget(self.engagement_card)
        layout.addWidget(self.focus_card)
        layout.addWidget(self.relaxation_card)

        # Band powers section
        band_title = QtWidgets.QLabel("Band Powers")
        band_title.setStyleSheet(f"""
            font-size: 12px;
            font-weight: bold;
            color: {DARK_THEME['text']};
            padding-top: 8px;
        """)
        layout.addWidget(band_title)

        self.band_chart = BandPowerChart(parent=self)
        self.band_chart.setMinimumHeight(120)
        self.band_chart.setMaximumHeight(180)
        layout.addWidget(self.band_chart)

        # Stretch at bottom
        layout.addStretch()

    def update_metrics(self, engagement: float, focus: float, relaxation: float):
        """Update all metric displays."""
        self.engagement_card.update_value(engagement)
        self.focus_card.update_value(focus)
        self.relaxation_card.update_value(relaxation)

    def update_band_powers(self, powers: Dict[str, float]):
        """Update band power chart."""
        self.band_chart.update_powers(powers)
