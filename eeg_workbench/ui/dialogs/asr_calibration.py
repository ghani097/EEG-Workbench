"""
ASR Calibration Dialog - Modal dialog for ASR baseline calibration.
"""
from typing import Callable, Optional
try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    from PySide2 import QtWidgets, QtCore, QtGui

from ...config.themes import DARK_THEME
from ...processing.asr.calibration import CalibrationState


class ASRCalibrationDialog(QtWidgets.QDialog):
    """
    Dialog for ASR calibration workflow.
    Shows progress, instructions, and handles the calibration process.
    """

    # Signals
    calibration_started = QtCore.pyqtSignal()
    calibration_cancelled = QtCore.pyqtSignal()

    def __init__(self, calibration_duration: float = 15.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ASR Calibration")
        self.setMinimumSize(400, 300)
        self.setModal(True)
        self.calibration_duration = calibration_duration
        self.elapsed_time = 0.0
        self.is_calibrating = False

        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(16)

        # Header
        header = QtWidgets.QLabel("ASR Calibration")
        header.setStyleSheet(f"""
            font-size: 18px;
            font-weight: bold;
            color: {DARK_THEME['text']};
        """)
        header.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(header)

        # Instructions
        self.instructions = QtWidgets.QLabel("""
            <p>Artifact Subspace Reconstruction (ASR) needs a baseline recording
            of clean EEG to calibrate the artifact detection threshold.</p>

            <p><b>Instructions:</b></p>
            <ol>
                <li>Sit still and relax</li>
                <li>Keep your eyes open, looking at a fixed point</li>
                <li>Avoid blinking, jaw clenching, or movement</li>
                <li>Breathe normally</li>
            </ol>

            <p>The calibration will take <b>{duration:.0f} seconds</b>.</p>
        """.format(duration=self.calibration_duration))
        self.instructions.setStyleSheet(f"""
            color: {DARK_THEME['text']};
            background-color: {DARK_THEME['surface']};
            padding: 12px;
            border-radius: 8px;
        """)
        self.instructions.setWordWrap(True)
        layout.addWidget(self.instructions)

        # Progress section
        progress_widget = QtWidgets.QWidget()
        progress_layout = QtWidgets.QVBoxLayout(progress_widget)

        self.status_label = QtWidgets.QLabel("Ready to start")
        self.status_label.setStyleSheet(f"color: {DARK_THEME['text_secondary']}; font-size: 12px;")
        self.status_label.setAlignment(QtCore.Qt.AlignCenter)
        progress_layout.addWidget(self.status_label)

        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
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
        progress_layout.addWidget(self.progress_bar)

        self.time_label = QtWidgets.QLabel("0:00 / {:.0f}:00".format(self.calibration_duration))
        self.time_label.setStyleSheet(f"color: {DARK_THEME['text']}; font-size: 14px;")
        self.time_label.setAlignment(QtCore.Qt.AlignCenter)
        progress_layout.addWidget(self.time_label)

        layout.addWidget(progress_widget)

        # Spacer
        layout.addStretch()

        # Buttons
        button_layout = QtWidgets.QHBoxLayout()

        self.cancel_btn = QtWidgets.QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self._on_cancel)

        self.start_btn = QtWidgets.QPushButton("Start Calibration")
        self.start_btn.clicked.connect(self._on_start)
        self.start_btn.setStyleSheet(f"""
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
        """)

        button_layout.addWidget(self.cancel_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.start_btn)

        layout.addLayout(button_layout)

    def setup_timer(self):
        """Setup the calibration timer."""
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._on_timer_tick)
        self.timer.setInterval(100)  # 100ms tick

    def _on_start(self):
        """Start the calibration process."""
        self.is_calibrating = True
        self.elapsed_time = 0.0
        self.start_btn.setEnabled(False)
        self.status_label.setText("Calibrating... Please stay still")
        self.status_label.setStyleSheet(f"color: {DARK_THEME['warning']}; font-size: 12px;")
        self.timer.start()
        self.calibration_started.emit()

    def _on_timer_tick(self):
        """Handle timer tick during calibration."""
        self.elapsed_time += 0.1

        # Update progress
        progress = min(100, int((self.elapsed_time / self.calibration_duration) * 100))
        self.progress_bar.setValue(progress)

        # Update time display
        elapsed_sec = int(self.elapsed_time)
        total_sec = int(self.calibration_duration)
        self.time_label.setText(f"{elapsed_sec // 60}:{elapsed_sec % 60:02d} / {total_sec // 60}:{total_sec % 60:02d}")

        # Check if complete
        if self.elapsed_time >= self.calibration_duration:
            self._on_complete()

    def _on_complete(self):
        """Handle calibration completion."""
        self.timer.stop()
        self.is_calibrating = False
        self.status_label.setText("Calibration Complete!")
        self.status_label.setStyleSheet(f"color: {DARK_THEME['success']}; font-size: 12px;")
        self.progress_bar.setValue(100)

        # Close after short delay
        QtCore.QTimer.singleShot(1000, self.accept)

    def _on_cancel(self):
        """Handle cancel button."""
        if self.is_calibrating:
            self.timer.stop()
            self.is_calibrating = False
            self.calibration_cancelled.emit()
        self.reject()

    def set_progress(self, progress: float):
        """Set calibration progress externally (0-1)."""
        self.progress_bar.setValue(int(progress * 100))

    def set_state(self, state: CalibrationState, message: str = ""):
        """Update dialog state from external calibration manager."""
        if state == CalibrationState.COLLECTING:
            self.status_label.setText(message or "Collecting baseline data...")
            self.status_label.setStyleSheet(f"color: {DARK_THEME['warning']}; font-size: 12px;")
        elif state == CalibrationState.COMPLETE:
            self._on_complete()
        elif state == CalibrationState.FAILED:
            self.timer.stop()
            self.is_calibrating = False
            self.status_label.setText(message or "Calibration failed")
            self.status_label.setStyleSheet(f"color: {DARK_THEME['error']}; font-size: 12px;")
            self.start_btn.setEnabled(True)
            self.start_btn.setText("Retry")

    def closeEvent(self, event):
        """Handle dialog close."""
        if self.is_calibrating:
            self.timer.stop()
            self.calibration_cancelled.emit()
        event.accept()
