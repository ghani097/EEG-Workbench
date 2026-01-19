"""
Metric Gauge Widgets - Circular gauges for cognitive metrics.
"""

import numpy as np
from typing import Optional

try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    try:
        from PyQt6 import QtWidgets, QtCore, QtGui
    except ImportError:
        from PySide6 import QtWidgets, QtCore, QtGui


class CircularGauge(QtWidgets.QWidget):
    """
    Circular gauge widget for displaying a single metric.

    Features:
    - Arc-based value display
    - Configurable color
    - Title label
    - Percentage display
    """

    def __init__(
        self,
        title: str,
        color: str,
        parent: Optional[QtWidgets.QWidget] = None
    ):
        super().__init__(parent)

        self.title = title
        self.color = color
        self._value = 0.0

        self.setMinimumSize(100, 120)
        self.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Expanding
        )

    def setValue(self, value: float) -> None:
        """Set gauge value (0.0 to 1.0)."""
        self._value = float(np.clip(value, 0.0, 1.0))
        self.update()

    def value(self) -> float:
        """Get current value."""
        return self._value

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        """Custom paint for circular gauge."""
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        # Calculate gauge dimensions
        margin = 10
        gauge_size = min(w - 2 * margin, h - 35 - margin)
        gauge_x = (w - gauge_size) / 2
        gauge_y = margin

        rect = QtCore.QRectF(gauge_x, gauge_y, gauge_size, gauge_size)

        # Draw background arc
        pen = QtGui.QPen(QtGui.QColor('#333333'))
        pen.setWidth(8)
        pen.setCapStyle(QtCore.Qt.RoundCap)
        painter.setPen(pen)

        # Arc spans 270 degrees, starting from bottom-left
        start_angle = 225 * 16  # Qt uses 1/16th of a degree
        span_angle = -270 * 16
        painter.drawArc(rect, start_angle, span_angle)

        # Draw value arc
        pen.setColor(QtGui.QColor(self.color))
        painter.setPen(pen)

        value_span = int(-270 * 16 * self._value)
        painter.drawArc(rect, start_angle, value_span)

        # Draw value text in center
        painter.setPen(QtGui.QColor('white'))
        font = painter.font()
        font.setPointSize(18)
        font.setBold(True)
        painter.setFont(font)

        text = f"{self._value * 100:.0f}%"
        text_rect = QtCore.QRectF(gauge_x, gauge_y, gauge_size, gauge_size)
        painter.drawText(text_rect, QtCore.Qt.AlignCenter, text)

        # Draw title below gauge
        font.setPointSize(10)
        font.setBold(False)
        painter.setFont(font)

        title_rect = QtCore.QRectF(0, h - 25, w, 20)
        painter.drawText(title_rect, QtCore.Qt.AlignCenter, self.title)


class MetricGauge(QtWidgets.QWidget):
    """
    Combined metric gauge with label and trend indicator.
    """

    def __init__(
        self,
        title: str,
        color: str,
        parent: Optional[QtWidgets.QWidget] = None
    ):
        super().__init__(parent)

        self._setup_ui(title, color)
        self._value = 0.0
        self._trend = 0.0  # Positive = increasing, negative = decreasing

    def _setup_ui(self, title: str, color: str) -> None:
        """Set up the UI components."""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # Circular gauge
        self.gauge = CircularGauge(title, color)
        layout.addWidget(self.gauge)

        # Trend indicator
        self.trend_label = QtWidgets.QLabel()
        self.trend_label.setAlignment(QtCore.Qt.AlignCenter)
        self.trend_label.setStyleSheet("color: #888888; font-size: 9pt;")
        layout.addWidget(self.trend_label)

    def setValue(self, value: float, trend: float = 0.0) -> None:
        """
        Set gauge value and trend.

        Args:
            value: Value (0.0 to 1.0)
            trend: Trend direction (positive = up, negative = down)
        """
        old_value = self._value
        self._value = float(np.clip(value, 0.0, 1.0))
        self._trend = trend

        self.gauge.setValue(self._value)

        # Update trend indicator
        if trend > 0.01:
            self.trend_label.setText("↑ Increasing")
            self.trend_label.setStyleSheet("color: #10B981; font-size: 9pt;")
        elif trend < -0.01:
            self.trend_label.setText("↓ Decreasing")
            self.trend_label.setStyleSheet("color: #EF4444; font-size: 9pt;")
        else:
            self.trend_label.setText("→ Stable")
            self.trend_label.setStyleSheet("color: #888888; font-size: 9pt;")

    def value(self) -> float:
        """Get current value."""
        return self._value


class MetricGaugeRow(QtWidgets.QWidget):
    """
    Row of three metric gauges (Engagement, Focus, Relaxation).
    """

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)

        self._setup_ui()

    def _setup_ui(self) -> None:
        """Set up the UI components."""
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.engagement = MetricGauge("Engagement", "#FF6B6B")
        self.focus = MetricGauge("Focus", "#4ECDC4")
        self.relaxation = MetricGauge("Relaxation", "#45B7D1")

        layout.addWidget(self.engagement)
        layout.addWidget(self.focus)
        layout.addWidget(self.relaxation)

    def update_metrics(
        self,
        engagement: float,
        focus: float,
        relaxation: float,
        trends: Optional[dict] = None
    ) -> None:
        """
        Update all three metrics.

        Args:
            engagement: Engagement value (0-1)
            focus: Focus value (0-1)
            relaxation: Relaxation value (0-1)
            trends: Optional dict with trend values
        """
        trends = trends or {}
        self.engagement.setValue(engagement, trends.get('engagement', 0))
        self.focus.setValue(focus, trends.get('focus', 0))
        self.relaxation.setValue(relaxation, trends.get('relaxation', 0))
