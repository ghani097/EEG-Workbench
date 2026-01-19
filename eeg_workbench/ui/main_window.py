"""
Main Window - Primary application window with docking layout.
"""
import numpy as np
from typing import Optional, List
from pathlib import Path
try:
    from PyQt5 import QtWidgets, QtCore, QtGui
except ImportError:
    from PySide2 import QtWidgets, QtCore, QtGui

from .dock_manager import DockManager, DockArea
from .toolbar import MainToolbar
from .dialogs.stream_selector import StreamSelectorDialog
from .dialogs.asr_calibration import ASRCalibrationDialog
from .dialogs.eeg_validation import EEGValidationDialog, EEGValidationCollectorDialog

from ..config.settings import Settings, STANDARD_10_20_CHANNELS
from ..config.themes import DARK_THEME, apply_dark_theme

from ..core.lsl_reader import LSLReader
from ..core.signal_buffer import SignalBuffer
from ..core.stream_discovery import discover_streams

from ..processing.filters import RealTimeFilter
from ..processing.fft_analysis import compute_band_powers, compute_channel_band_powers
from ..processing.metrics import CognitiveMetrics
from ..processing.connectivity import compute_coherence_matrix
from ..processing.asr.asr_processor import ASRProcessor
from ..processing.asr.calibration import ASRCalibrationManager, CalibrationState
from ..processing.eeg_validator import EEGValidator

from ..visualization.panels.dashboard_panel import DashboardPanel
from ..visualization.panels.signal_panel import SignalPanel
from ..visualization.panels.connectivity_panel import ConnectivityPanel
from ..visualization.widgets.topoplot_2d import Topoplot2D
from ..visualization.widgets.topoplot_3d import Topoplot3D
from ..visualization.widgets.spectrogram import SpectrogramWidget


class MainWindow(QtWidgets.QMainWindow):
    """
    Main application window with:
    - Dockable panel layout (PyQtAds or QDockWidget fallback)
    - Real-time LSL streaming
    - ASR artifact removal
    - Multiple visualization panels
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("EEG Workbench")
        self.setMinimumSize(1200, 800)

        # Settings
        self.settings = Settings()

        # Data components
        self.lsl_reader: Optional[LSLReader] = None
        self.signal_buffer: Optional[SignalBuffer] = None
        self.asr_processor: Optional[ASRProcessor] = None
        self.asr_calibration: Optional[ASRCalibrationManager] = None
        self.realtime_filter: Optional[RealTimeFilter] = None
        self.cognitive_metrics: Optional[CognitiveMetrics] = None

        # State
        self.is_connected = False
        self.channel_names: List[str] = []
        self.sample_rate = 250.0
        self.validate_eeg_on_connect = True  # EEG validation setting
        self._validation_dialog = None

        # Apply theme
        apply_dark_theme(self)

        # Setup UI
        self.setup_ui()
        self.setup_timer()
        self.setup_connections()

        # Initial stream discovery
        self.refresh_streams()

    def setup_ui(self):
        """Setup the main UI components."""
        # Central widget placeholder (needed for dock manager)
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)

        # Toolbar
        self.toolbar = MainToolbar(self)
        self.addToolBar(self.toolbar)

        # Dock manager
        self.dock_manager = DockManager(self)

        # Create panels
        self._create_panels()

        # Status bar
        self.statusBar().showMessage("Ready")
        self._create_status_widgets()

    def _create_panels(self):
        """Create and dock all visualization panels."""
        # Signal panel (center)
        self.signal_panel = SignalPanel()
        self.dock_manager.set_central_widget(self.signal_panel)

        # Dashboard panel (right)
        self.dashboard_panel = DashboardPanel()
        self.dock_manager.add_dock_widget(
            "dashboard", self.dashboard_panel,
            DockArea.RIGHT, "Mental Workload"
        )

        # 3D Head (bottom left)
        self.topoplot_3d = Topoplot3D()
        self.dock_manager.add_dock_widget(
            "topoplot_3d", self.topoplot_3d,
            DockArea.BOTTOM, "3D Head"
        )

        # 2D Topoplot (bottom)
        self.topoplot_2d = Topoplot2D()
        self.dock_manager.add_dock_widget(
            "topoplot_2d", self.topoplot_2d,
            DockArea.BOTTOM, "Topoplot"
        )

        # Spectrogram (bottom)
        self.spectrogram = SpectrogramWidget()
        self.dock_manager.add_dock_widget(
            "spectrogram", self.spectrogram,
            DockArea.BOTTOM, "Spectrogram"
        )

        # Connectivity panel (bottom right)
        self.connectivity_panel = ConnectivityPanel()
        self.dock_manager.add_dock_widget(
            "connectivity", self.connectivity_panel,
            DockArea.BOTTOM, "Connectivity"
        )

    def _create_status_widgets(self):
        """Create status bar widgets."""
        # Connection status
        self.status_connection = QtWidgets.QLabel("Disconnected")
        self.status_connection.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.statusBar().addPermanentWidget(self.status_connection)

        # Sample rate
        self.status_rate = QtWidgets.QLabel("-- Hz")
        self.status_rate.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.statusBar().addPermanentWidget(self.status_rate)

        # ASR status
        self.status_asr = QtWidgets.QLabel("ASR: Off")
        self.status_asr.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.statusBar().addPermanentWidget(self.status_asr)

        # EEG validation status
        self.status_eeg = QtWidgets.QLabel("EEG: --")
        self.status_eeg.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.statusBar().addPermanentWidget(self.status_eeg)

        # FPS
        self.status_fps = QtWidgets.QLabel("-- FPS")
        self.status_fps.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.statusBar().addPermanentWidget(self.status_fps)

    def setup_timer(self):
        """Setup the UI update timer."""
        self.update_timer = QtCore.QTimer(self)
        self.update_timer.timeout.connect(self.update_visualizations)
        self.update_timer.setInterval(50)  # 20 Hz update rate

        # FPS tracking
        self.frame_count = 0
        self.fps_timer = QtCore.QTimer(self)
        self.fps_timer.timeout.connect(self._update_fps)
        self.fps_timer.setInterval(1000)

    def setup_connections(self):
        """Connect signals to slots."""
        # Toolbar signals
        self.toolbar.connect_clicked.connect(self.connect_stream)
        self.toolbar.disconnect_clicked.connect(self.disconnect_stream)
        self.toolbar.refresh_streams_clicked.connect(self.refresh_streams)
        self.toolbar.asr_toggle_clicked.connect(self.toggle_asr)
        self.toolbar.asr_calibrate_clicked.connect(self.start_asr_calibration)
        self.toolbar.eeg_validate_clicked.connect(self.validate_eeg_now)
        self.toolbar.save_layout_clicked.connect(self.save_layout)
        self.toolbar.load_layout_clicked.connect(self.load_layout)
        self.toolbar.settings_clicked.connect(self.show_settings)

        # Stream selector
        self.toolbar.stream_selector.stream_selected.connect(self._on_stream_selected)

    def refresh_streams(self):
        """Refresh the list of available LSL streams."""
        streams = discover_streams(timeout=1.0)
        stream_names = [s.name for s in streams]
        self.toolbar.set_streams(stream_names)
        self.statusBar().showMessage(f"Found {len(streams)} LSL stream(s)", 3000)

    def _on_stream_selected(self, stream_name: str):
        """Handle stream selection."""
        self.statusBar().showMessage(f"Selected stream: {stream_name}", 2000)

    def connect_stream(self):
        """Connect to the selected LSL stream."""
        stream_name = self.toolbar.get_selected_stream()
        if not stream_name:
            QtWidgets.QMessageBox.warning(
                self, "No Stream",
                "Please select an LSL stream first."
            )
            return

        try:
            # Find stream info
            streams = discover_streams(timeout=2.0)
            stream_info = next((s for s in streams if s.name == stream_name), None)

            if not stream_info:
                raise RuntimeError(f"Stream '{stream_name}' not found")

            # Initialize components
            n_channels = stream_info.channel_count
            self.sample_rate = stream_info.sample_rate or 250.0

            # Channel names (use standard 10-20 for first channels, generic for rest)
            n_standard = len(STANDARD_10_20_CHANNELS)
            if n_channels <= n_standard:
                self.channel_names = STANDARD_10_20_CHANNELS[:n_channels]
            else:
                self.channel_names = list(STANDARD_10_20_CHANNELS) + [
                    f"AUX{i+1}" for i in range(n_channels - n_standard)
                ]

            # Create signal buffer
            self.signal_buffer = SignalBuffer(
                n_channels=n_channels,
                sample_rate=self.sample_rate,
                buffer_seconds=self.settings.buffer_duration
            )

            # Create LSL reader
            self.lsl_reader = LSLReader(
                stream_name=stream_name,
                buffer=self.signal_buffer
            )

            # Create processing components
            self.realtime_filter = RealTimeFilter(
                sample_rate=self.sample_rate,
                n_channels=n_channels,
                low_freq=1.0,
                high_freq=50.0
            )

            self.cognitive_metrics = CognitiveMetrics(
                sample_rate=self.sample_rate
            )

            # Initialize ASR processor
            self.asr_processor = ASRProcessor(
                sample_rate=self.sample_rate,
                n_channels=n_channels
            )

            self.asr_calibration = ASRCalibrationManager(
                sample_rate=self.sample_rate,
                n_channels=n_channels
            )

            # Update UI
            self.signal_panel.set_channel_names(self.channel_names)
            self.connectivity_panel.set_channel_names(self.channel_names)
            self.topoplot_2d.set_channel_names(self.channel_names)
            self.topoplot_3d.set_channel_names(self.channel_names)
            self.spectrogram.set_channels(self.channel_names)

            # Start streaming
            self.lsl_reader.start()
            self.update_timer.start()
            self.fps_timer.start()

            self.is_connected = True
            self.toolbar.set_connected(True)
            self._update_status_connection()

            self.statusBar().showMessage(f"Connected to {stream_name}", 3000)

            # Trigger EEG validation if enabled
            if self.validate_eeg_on_connect:
                QtCore.QTimer.singleShot(500, self._start_eeg_validation)

        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self, "Connection Error",
                f"Failed to connect: {str(e)}"
            )

    def disconnect_stream(self):
        """Disconnect from the current LSL stream."""
        self.update_timer.stop()
        self.fps_timer.stop()

        if self.lsl_reader:
            self.lsl_reader.stop()
            self.lsl_reader = None

        self.signal_buffer = None
        self.is_connected = False
        self.toolbar.set_connected(False)
        self._update_status_connection()

        self.statusBar().showMessage("Disconnected", 3000)

    def update_visualizations(self):
        """Update all visualization panels with new data."""
        if not self.signal_buffer:
            return

        try:
            # Get latest data (4 second window)
            data = self.signal_buffer.get_window(seconds=4.0)

            if data is None or data.size == 0:
                if self.frame_count % 100 == 0:
                    print(f"No data in buffer yet (frame {self.frame_count})")
                self.frame_count += 1
                return

            if self.frame_count == 0:
                print(f"Data received: shape={data.shape}, range=[{data.min():.2f}, {data.max():.2f}]")

            # Feed data to validation dialog if active
            if hasattr(self, '_feeding_validation') and self._feeding_validation:
                if self._validation_dialog is not None:
                    self._validation_dialog.add_data(data)

            # Apply ASR if active
            if self.asr_processor and self.asr_processor.is_calibrated:
                data = self.asr_processor.process(data)

            # Apply bandpass filter
            try:
                if self.realtime_filter:
                    filtered_data = self.realtime_filter.process(data)
                else:
                    filtered_data = data
            except Exception as e:
                print(f"Filter error: {e}")
                filtered_data = data

            # Update signal plot
            try:
                self.signal_panel.update_data(filtered_data, self.sample_rate)
            except Exception as e:
                print(f"Signal panel error: {e}")

            # Compute per-channel band powers for topoplot
            try:
                channel_band_powers = compute_channel_band_powers(filtered_data, self.sample_rate)
                if self.frame_count == 0:
                    print(f"Band powers computed: keys={list(channel_band_powers.keys())}")
            except Exception as e:
                print(f"Band power error: {e}")
                import traceback
                traceback.print_exc()
                channel_band_powers = {}

            # Update topoplot with alpha power (per-channel values)
            # Note: Keys may be capitalized ('Alpha') or lowercase ('alpha')
            try:
                alpha_key = 'Alpha' if 'Alpha' in channel_band_powers else 'alpha'
                if alpha_key in channel_band_powers:
                    alpha_values = channel_band_powers[alpha_key]
                    if self.frame_count == 0:
                        print(f"Topoplot update: {len(alpha_values)} values, range [{alpha_values.min():.2f}, {alpha_values.max():.2f}]")
                    self.topoplot_2d.update_values(alpha_values)
                    self.topoplot_3d.update_values(alpha_values)
            except Exception as e:
                print(f"Topoplot error: {e}")
                import traceback
                traceback.print_exc()

            # Update dashboard
            try:
                if self.cognitive_metrics:
                    metrics = self.cognitive_metrics.compute(filtered_data)
                    self.dashboard_panel.update_metrics(
                        metrics.get('engagement', 0.0),
                        metrics.get('focus', 0.0),
                        metrics.get('relaxation', 0.0)
                    )

                    # Update band power chart with mean across channels
                    mean_powers = {band: float(np.mean(values)) for band, values in channel_band_powers.items()}
                    self.dashboard_panel.update_band_powers(mean_powers)
            except Exception as e:
                print(f"Dashboard error: {e}")

            # Update spectrogram (uses selected channel from dropdown)
            try:
                self.spectrogram.update_data(filtered_data, self.sample_rate)
            except Exception as e:
                print(f"Spectrogram error: {e}")

            # Update connectivity (less frequently)
            try:
                if self.frame_count % 5 == 0:  # Every 250ms at 20Hz
                    coherence = compute_coherence_matrix(filtered_data, self.sample_rate)
                    self.connectivity_panel.update_matrix(coherence)
            except Exception as e:
                print(f"Connectivity error: {e}")

            self.frame_count += 1

        except Exception as e:
            print(f"Visualization error: {e}")

    def _update_fps(self):
        """Update FPS display."""
        self.status_fps.setText(f"{self.frame_count} FPS")
        self.frame_count = 0

    def _update_status_connection(self):
        """Update connection status display."""
        if self.is_connected:
            self.status_connection.setText("Connected")
            self.status_connection.setStyleSheet(f"color: {DARK_THEME['success']};")
            self.status_rate.setText(f"{self.sample_rate:.0f} Hz")
        else:
            self.status_connection.setText("Disconnected")
            self.status_connection.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
            self.status_rate.setText("-- Hz")

    def toggle_asr(self):
        """Toggle ASR on/off."""
        if not self.asr_processor:
            return

        if self.asr_processor.enabled:
            self.asr_processor.disable()
            self.toolbar.set_asr_state('inactive')
            self.status_asr.setText("ASR: Off")
        else:
            if self.asr_processor.is_calibrated:
                self.asr_processor.enable()
                self.toolbar.set_asr_state('active')
                self.status_asr.setText("ASR: On")
            else:
                QtWidgets.QMessageBox.information(
                    self, "ASR Not Calibrated",
                    "Please calibrate ASR first by clicking the Calibrate button."
                )

    def start_asr_calibration(self):
        """Start ASR calibration dialog."""
        if not self.is_connected:
            QtWidgets.QMessageBox.warning(
                self, "Not Connected",
                "Please connect to an LSL stream first."
            )
            return

        dialog = ASRCalibrationDialog(
            calibration_duration=self.settings.asr_calibration_duration,
            parent=self
        )

        # Connect calibration signals
        dialog.calibration_started.connect(self._on_calibration_started)
        dialog.calibration_cancelled.connect(self._on_calibration_cancelled)

        self.toolbar.set_asr_state('calibrating')
        result = dialog.exec_()

        if result == QtWidgets.QDialog.Accepted:
            self._on_calibration_complete()
        else:
            self.toolbar.set_asr_state('inactive')

    def _on_calibration_started(self):
        """Handle calibration start."""
        if self.asr_calibration:
            self.asr_calibration.start()
        if self.asr_processor:
            self.asr_processor.start_calibration()

    def _on_calibration_cancelled(self):
        """Handle calibration cancellation."""
        if self.asr_calibration:
            self.asr_calibration.cancel()
        self.toolbar.set_asr_state('inactive')

    def _on_calibration_complete(self):
        """Handle calibration completion."""
        # ASRProcessor.is_calibrated becomes True automatically after calibration
        self.toolbar.set_asr_state('active')
        self.status_asr.setText("ASR: On")
        self.statusBar().showMessage("ASR calibration complete!", 3000)

    def save_layout(self):
        """Save current dock layout to file."""
        filepath, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Save Layout",
            str(Path.home() / ".eeg_workbench" / "layouts"),
            "Layout Files (*.layout)"
        )
        if filepath:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            self.dock_manager.save_layout(Path(filepath))
            self.statusBar().showMessage(f"Layout saved to {filepath}", 3000)

    def load_layout(self):
        """Load dock layout from file."""
        filepath, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Load Layout",
            str(Path.home() / ".eeg_workbench" / "layouts"),
            "Layout Files (*.layout)"
        )
        if filepath:
            if self.dock_manager.restore_layout(Path(filepath)):
                self.statusBar().showMessage(f"Layout loaded from {filepath}", 3000)
            else:
                QtWidgets.QMessageBox.warning(
                    self, "Load Failed",
                    "Failed to load layout file."
                )

    def show_settings(self):
        """Show settings dialog."""
        # TODO: Implement settings dialog
        QtWidgets.QMessageBox.information(
            self, "Settings",
            "Settings dialog not yet implemented."
        )

    def _start_eeg_validation(self):
        """Start EEG data validation after connection."""
        if not self.is_connected or not self.signal_buffer:
            return

        # Create validation collector dialog
        self._validation_dialog = EEGValidationCollectorDialog(
            sample_rate=self.sample_rate,
            duration=5.0,
            parent=self
        )

        # Connect to receive data updates
        self._validation_dialog.validation_complete.connect(self._on_validation_complete)

        # Start collection
        self._validation_dialog.start_collection()

        # Feed data to the collector during updates
        self._feeding_validation = True

        self._validation_dialog.exec_()
        self._feeding_validation = False

    def _on_validation_complete(self, result):
        """Handle EEG validation completion."""
        if result:
            score = result.overall_score
            if result.is_likely_eeg:
                self.status_eeg.setText(f"EEG: {score:.0f}%")
                self.status_eeg.setStyleSheet(f"color: {DARK_THEME['success']};")
                self.statusBar().showMessage(
                    f"EEG validation passed ({score:.0f}% resemblance)", 5000
                )
            else:
                self.status_eeg.setText(f"EEG: {score:.0f}%")
                self.status_eeg.setStyleSheet(f"color: {DARK_THEME['warning']};")
                self.statusBar().showMessage(
                    f"EEG validation: {score:.0f}% resemblance (may not be real EEG)", 5000
                )
        else:
            self.status_eeg.setText("EEG: Skipped")
            self.status_eeg.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")

    def validate_eeg_now(self):
        """Manually trigger EEG validation."""
        if not self.is_connected:
            QtWidgets.QMessageBox.warning(
                self, "Not Connected",
                "Please connect to an LSL stream first."
            )
            return

        if not self.signal_buffer:
            return

        # Get recent data from buffer
        data = self.signal_buffer.get_window(seconds=5.0)
        if data is None or data.size == 0:
            QtWidgets.QMessageBox.warning(
                self, "No Data",
                "Not enough data in buffer for validation."
            )
            return

        # Run validation
        validator = EEGValidator(self.sample_rate)
        result = validator.validate(data)

        # Show results dialog
        dialog = EEGValidationDialog(self)
        dialog.set_result(result)
        dialog.exec_()

        # Update status
        self._on_validation_complete(result)

    def closeEvent(self, event):
        """Handle window close."""
        if self.is_connected:
            self.disconnect_stream()
        event.accept()
