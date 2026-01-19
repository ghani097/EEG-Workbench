"""
EEG Validation Dialog - Shows EEG resemblance score and lets user decide to proceed.
"""
from typing import Optional
import numpy as np

try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    from PySide2 import QtWidgets, QtCore, QtGui

from ...config.themes import DARK_THEME
from ...processing.eeg_validator import EEGValidator, ValidationResult


class CircularScoreWidget(QtWidgets.QWidget):
    """Circular progress/score display widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(150, 150)
        self._score = 0.0
        self._color = DARK_THEME['primary']

    def set_score(self, score: float):
        """Set score (0-100)."""
        self._score = max(0, min(100, score))

        # Color based on score
        if self._score >= 70:
            self._color = DARK_THEME['success']
        elif self._score >= 50:
            self._color = DARK_THEME['warning']
        else:
            self._color = DARK_THEME['error']

        self.update()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        # Calculate dimensions
        size = min(self.width(), self.height()) - 20
        x = (self.width() - size) // 2
        y = (self.height() - size) // 2
        rect = QtCore.QRect(x, y, size, size)

        # Draw background circle
        pen = QtGui.QPen(QtGui.QColor(DARK_THEME['surface_light']))
        pen.setWidth(12)
        painter.setPen(pen)
        painter.drawEllipse(rect)

        # Draw progress arc
        pen.setColor(QtGui.QColor(self._color))
        pen.setCapStyle(QtCore.Qt.RoundCap)
        painter.setPen(pen)

        # Qt uses 1/16th of a degree, starts at 3 o'clock
        start_angle = 90 * 16  # Start at 12 o'clock
        span_angle = -int(self._score / 100 * 360 * 16)
        painter.drawArc(rect, start_angle, span_angle)

        # Draw score text
        painter.setPen(QtGui.QColor(DARK_THEME['text']))
        font = painter.font()
        font.setPointSize(24)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect, QtCore.Qt.AlignCenter, f"{self._score:.0f}%")


class CriterionBar(QtWidgets.QWidget):
    """Individual criterion score bar."""

    def __init__(self, name: str, parent=None):
        super().__init__(parent)
        self.name = name
        self._score = 0.0

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)

        self.label = QtWidgets.QLabel(name)
        self.label.setMinimumWidth(130)
        self.label.setStyleSheet(f"color: {DARK_THEME['text']};")
        layout.addWidget(self.label)

        self.bar = QtWidgets.QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(True)
        self.bar.setFormat("%v%")
        self.bar.setFixedHeight(20)
        layout.addWidget(self.bar)

        self.status = QtWidgets.QLabel("--")
        self.status.setFixedWidth(30)
        self.status.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.status)

    def set_score(self, score: float):
        self._score = score
        self.bar.setValue(int(score))

        # Color and status based on score
        if score >= 70:
            color = DARK_THEME['success']
            status = "OK"
        elif score >= 50:
            color = DARK_THEME['warning']
            status = "!"
        else:
            color = DARK_THEME['error']
            status = "X"

        self.status.setText(status)
        self.status.setStyleSheet(f"color: {color}; font-weight: bold;")

        self.bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {DARK_THEME['surface_light']};
                border-radius: 3px;
                background-color: {DARK_THEME['surface']};
                text-align: center;
                color: {DARK_THEME['text']};
            }}
            QProgressBar::chunk {{
                background-color: {color};
                border-radius: 2px;
            }}
        """)


class EEGValidationDialog(QtWidgets.QDialog):
    """
    Dialog to display EEG validation results and let user decide to proceed.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("EEG Data Validation")
        self.setMinimumSize(500, 500)
        self.setModal(True)

        self._result: Optional[ValidationResult] = None
        self._validation_done = False

        self.setup_ui()

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(16)

        # Header
        header = QtWidgets.QLabel("EEG Data Validation")
        header.setStyleSheet(f"""
            font-size: 18px;
            font-weight: bold;
            color: {DARK_THEME['text']};
        """)
        header.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(header)

        # Description
        desc = QtWidgets.QLabel(
            "Analyzing incoming data to verify it resembles real EEG signals..."
        )
        desc.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        desc.setAlignment(QtCore.Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)
        self.desc_label = desc

        # Score display
        score_layout = QtWidgets.QHBoxLayout()
        score_layout.addStretch()

        self.score_widget = CircularScoreWidget()
        score_layout.addWidget(self.score_widget)

        score_layout.addStretch()
        layout.addLayout(score_layout)

        # Verdict
        self.verdict_label = QtWidgets.QLabel("Analyzing...")
        self.verdict_label.setStyleSheet(f"""
            font-size: 14px;
            font-weight: bold;
            color: {DARK_THEME['text']};
        """)
        self.verdict_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.verdict_label)

        # Criterion breakdown
        criteria_group = QtWidgets.QGroupBox("Validation Criteria")
        criteria_group.setStyleSheet(f"""
            QGroupBox {{
                font-weight: bold;
                color: {DARK_THEME['text']};
                border: 1px solid {DARK_THEME['surface_light']};
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        criteria_layout = QtWidgets.QVBoxLayout(criteria_group)

        self.criterion_bars = {}
        criteria_names = [
            ('amplitude', 'Amplitude Range'),
            ('frequency_content', 'Frequency Content'),
            ('spectral_slope', 'Spectral Slope (1/f)'),
            ('channel_correlation', 'Channel Correlation'),
            ('temporal_dynamics', 'Temporal Dynamics')
        ]

        for key, display_name in criteria_names:
            bar = CriterionBar(display_name)
            self.criterion_bars[key] = bar
            criteria_layout.addWidget(bar)

        layout.addWidget(criteria_group)

        # Warnings
        self.warnings_group = QtWidgets.QGroupBox("Warnings")
        self.warnings_group.setStyleSheet(f"""
            QGroupBox {{
                font-weight: bold;
                color: {DARK_THEME['warning']};
                border: 1px solid {DARK_THEME['surface_light']};
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        warnings_layout = QtWidgets.QVBoxLayout(self.warnings_group)

        self.warnings_label = QtWidgets.QLabel("None")
        self.warnings_label.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.warnings_label.setWordWrap(True)
        warnings_layout.addWidget(self.warnings_label)

        layout.addWidget(self.warnings_group)
        self.warnings_group.hide()

        # Spacer
        layout.addStretch()

        # Buttons
        button_layout = QtWidgets.QHBoxLayout()

        self.cancel_btn = QtWidgets.QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)

        button_layout.addStretch()

        self.proceed_btn = QtWidgets.QPushButton("Proceed Anyway")
        self.proceed_btn.setEnabled(False)
        self.proceed_btn.clicked.connect(self.accept)
        self.proceed_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {DARK_THEME['warning']};
                color: white;
                padding: 10px 20px;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background-color: {DARK_THEME['primary']};
            }}
            QPushButton:disabled {{
                background-color: {DARK_THEME['surface_light']};
                color: {DARK_THEME['text_secondary']};
            }}
        """)
        button_layout.addWidget(self.proceed_btn)

        self.confirm_btn = QtWidgets.QPushButton("Looks Good!")
        self.confirm_btn.setEnabled(False)
        self.confirm_btn.clicked.connect(self.accept)
        self.confirm_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {DARK_THEME['success']};
                color: white;
                padding: 10px 20px;
                border-radius: 4px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {DARK_THEME['primary']};
            }}
            QPushButton:disabled {{
                background-color: {DARK_THEME['surface_light']};
                color: {DARK_THEME['text_secondary']};
            }}
        """)
        button_layout.addWidget(self.confirm_btn)

        layout.addLayout(button_layout)

    def set_result(self, result: ValidationResult):
        """Set validation result and update display."""
        self._result = result
        self._validation_done = True

        # Update score
        self.score_widget.set_score(result.overall_score)

        # Update criterion bars
        for key, bar in self.criterion_bars.items():
            if key in result.details:
                bar.set_score(result.details[key])

        # Update verdict
        if result.is_likely_eeg:
            self.verdict_label.setText("Data appears to be real EEG")
            self.verdict_label.setStyleSheet(f"""
                font-size: 14px;
                font-weight: bold;
                color: {DARK_THEME['success']};
            """)
            self.confirm_btn.setEnabled(True)
            self.confirm_btn.setFocus()
        else:
            self.verdict_label.setText("Data may not be real EEG")
            self.verdict_label.setStyleSheet(f"""
                font-size: 14px;
                font-weight: bold;
                color: {DARK_THEME['warning']};
            """)
            self.proceed_btn.setEnabled(True)

        # Update description
        self.desc_label.setText(
            f"Validation complete. Resemblance score: {result.overall_score:.1f}%"
        )

        # Show warnings if any
        if result.warnings:
            self.warnings_group.show()
            warnings_text = "\n".join(f"- {w}" for w in result.warnings)
            self.warnings_label.setText(warnings_text)

    def validate_data(self, data: np.ndarray, sample_rate: float = 250.0):
        """Run validation on data and display results."""
        validator = EEGValidator(sample_rate)
        result = validator.validate(data)
        self.set_result(result)
        return result

    @property
    def result(self) -> Optional[ValidationResult]:
        return self._result


class EEGValidationCollectorDialog(QtWidgets.QDialog):
    """
    Dialog that collects data for a few seconds, then validates.
    """

    # Signals
    validation_complete = QtCore.pyqtSignal(object)  # ValidationResult

    def __init__(self, sample_rate: float = 250.0, duration: float = 5.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("EEG Data Validation")
        self.setMinimumSize(400, 250)
        self.setModal(True)

        self.sample_rate = sample_rate
        self.duration = duration
        self.elapsed_time = 0.0
        self._data_buffer = []
        self._result: Optional[ValidationResult] = None

        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(16)

        # Header
        header = QtWidgets.QLabel("Collecting Data for Validation")
        header.setStyleSheet(f"""
            font-size: 16px;
            font-weight: bold;
            color: {DARK_THEME['text']};
        """)
        header.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(header)

        # Instructions
        instructions = QtWidgets.QLabel(
            f"Please wait while we collect {self.duration:.0f} seconds of data\n"
            "to verify it resembles real EEG..."
        )
        instructions.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        instructions.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(instructions)

        # Progress
        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {DARK_THEME['surface_light']};
                border-radius: 4px;
                background-color: {DARK_THEME['surface']};
                text-align: center;
                color: {DARK_THEME['text']};
            }}
            QProgressBar::chunk {{
                background-color: {DARK_THEME['primary']};
                border-radius: 3px;
            }}
        """)
        layout.addWidget(self.progress_bar)

        self.time_label = QtWidgets.QLabel(f"0:00 / {int(self.duration)}:00")
        self.time_label.setStyleSheet(f"color: {DARK_THEME['text']};")
        self.time_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.time_label)

        layout.addStretch()

        # Skip button
        button_layout = QtWidgets.QHBoxLayout()
        button_layout.addStretch()

        self.skip_btn = QtWidgets.QPushButton("Skip Validation")
        self.skip_btn.clicked.connect(self._on_skip)
        button_layout.addWidget(self.skip_btn)

        layout.addLayout(button_layout)

    def setup_timer(self):
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._on_timer_tick)
        self.timer.setInterval(100)

    def start_collection(self):
        """Start data collection."""
        self.elapsed_time = 0.0
        self._data_buffer = []
        self.timer.start()

    def add_data(self, data: np.ndarray):
        """Add incoming data to buffer."""
        self._data_buffer.append(data.copy())

    def _on_timer_tick(self):
        self.elapsed_time += 0.1

        progress = min(100, int((self.elapsed_time / self.duration) * 100))
        self.progress_bar.setValue(progress)

        elapsed_sec = int(self.elapsed_time)
        total_sec = int(self.duration)
        self.time_label.setText(
            f"{elapsed_sec // 60}:{elapsed_sec % 60:02d} / {total_sec // 60}:{total_sec % 60:02d}"
        )

        if self.elapsed_time >= self.duration:
            self._on_collection_complete()

    def _on_collection_complete(self):
        self.timer.stop()

        if self._data_buffer:
            # Concatenate all data
            try:
                full_data = np.concatenate(self._data_buffer, axis=1)
            except:
                full_data = np.concatenate(self._data_buffer, axis=0)
                if full_data.ndim == 1:
                    full_data = full_data.reshape(1, -1)

            # Validate
            validator = EEGValidator(self.sample_rate)
            self._result = validator.validate(full_data)

            # Show results dialog
            results_dialog = EEGValidationDialog(self)
            results_dialog.set_result(self._result)

            self.validation_complete.emit(self._result)

            if results_dialog.exec_() == QtWidgets.QDialog.Accepted:
                self.accept()
            else:
                self.reject()
        else:
            QtWidgets.QMessageBox.warning(
                self, "No Data",
                "No data was collected for validation."
            )
            self.reject()

    def _on_skip(self):
        """Skip validation."""
        self.timer.stop()
        self.accept()

    @property
    def result(self) -> Optional[ValidationResult]:
        return self._result
