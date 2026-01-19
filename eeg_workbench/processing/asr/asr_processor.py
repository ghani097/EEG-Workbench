"""
ASR Processor - Real-time Artifact Subspace Reconstruction.

Uses the asrpy library for artifact removal with a user-configurable
buffer window to create a seamless real-time experience.
"""

import numpy as np
from typing import Optional
import threading

try:
    from PyQt5 import QtCore
except ImportError:
    try:
        from PyQt6 import QtCore
    except ImportError:
        from PySide6 import QtCore


class ASRProcessor(QtCore.QObject):
    """
    Real-time ASR processor with visual feedback.

    Wraps the asrpy library and provides:
    - Progressive calibration with progress signals
    - Threaded processing to avoid UI blocking
    - Configurable buffer window (10-20 seconds)
    """

    # Signals
    calibration_started = QtCore.pyqtSignal()
    calibration_progress = QtCore.pyqtSignal(float)  # 0.0 to 1.0
    calibration_complete = QtCore.pyqtSignal()
    calibration_failed = QtCore.pyqtSignal(str)  # error message
    processing_active = QtCore.pyqtSignal(bool)

    def __init__(
        self,
        sample_rate: float,
        n_channels: int,
        cutoff: float = 20.0,
        window_seconds: float = 15.0,
        parent: Optional[QtCore.QObject] = None
    ):
        """
        Initialize ASR processor.

        Args:
            sample_rate: EEG sampling rate in Hz
            n_channels: Number of EEG channels
            cutoff: ASR cutoff parameter (default 20)
            window_seconds: Calibration window duration (10-20 seconds)
            parent: Qt parent object
        """
        super().__init__(parent)

        self.sample_rate = sample_rate
        self.n_channels = n_channels
        self.cutoff = cutoff
        self.window_seconds = max(10.0, min(30.0, window_seconds))

        self._asr = None
        self._calibrated = False
        self._calibration_data = []
        self._calibration_target_samples = int(sample_rate * window_seconds)
        self._lock = threading.Lock()

        # Check if asrpy is available
        self._asrpy_available = False
        self._mne_available = False
        try:
            import asrpy
            self._asrpy_available = True
        except ImportError:
            pass

        try:
            import mne
            self._mne_available = True
        except ImportError:
            pass

    @property
    def is_available(self) -> bool:
        """Check if ASR library is available."""
        return self._asrpy_available and self._mne_available

    @property
    def is_calibrated(self) -> bool:
        """Check if ASR has been calibrated."""
        return self._calibrated

    def start_calibration(self) -> bool:
        """
        Begin collecting calibration data.

        Returns:
            True if calibration started, False if ASR not available
        """
        if not self.is_available:
            self.calibration_failed.emit("ASR libraries not installed")
            return False

        with self._lock:
            self._calibration_data = []
            self._calibrated = False
            self._asr = None

        self.calibration_started.emit()
        return True

    def add_calibration_data(self, data: np.ndarray) -> bool:
        """
        Add data chunk to calibration buffer.

        Args:
            data: EEG data (channels x samples)

        Returns:
            True if calibration complete, False if more data needed
        """
        if not self.is_available:
            return False

        with self._lock:
            # Ensure correct shape
            if data.ndim == 1:
                data = data.reshape(-1, 1)
            if data.shape[0] != self.n_channels:
                if data.shape[1] == self.n_channels:
                    data = data.T

            self._calibration_data.append(data.copy())

            # Calculate progress
            total_samples = sum(d.shape[1] for d in self._calibration_data)
            progress = min(1.0, total_samples / self._calibration_target_samples)
            self.calibration_progress.emit(progress)

            # Check if we have enough data
            if total_samples >= self._calibration_target_samples:
                self._complete_calibration()
                return True

        return False

    def _complete_calibration(self) -> None:
        """Finalize calibration with collected data."""
        try:
            import asrpy
            import mne

            # Concatenate calibration data
            cal_data = np.concatenate(self._calibration_data, axis=1)

            # Create MNE Raw object for asrpy
            ch_names = [f'EEG{i:02d}' for i in range(self.n_channels)]
            info = mne.create_info(
                ch_names=ch_names,
                sfreq=self.sample_rate,
                ch_types=['eeg'] * self.n_channels
            )
            raw = mne.io.RawArray(cal_data, info, verbose=False)

            # Create and fit ASR
            self._asr = asrpy.ASR(sfreq=self.sample_rate, cutoff=self.cutoff)
            self._asr.fit(raw)

            self._calibrated = True
            self._calibration_data = []  # Free memory
            self.calibration_complete.emit()

        except Exception as e:
            self._calibrated = False
            self.calibration_failed.emit(str(e))

    def process(self, data: np.ndarray) -> np.ndarray:
        """
        Apply ASR to data chunk.

        Args:
            data: EEG data (channels x samples)

        Returns:
            Cleaned data (same shape as input)
        """
        if not self._calibrated or self._asr is None:
            return data

        try:
            import mne

            self.processing_active.emit(True)

            # Ensure correct shape
            if data.ndim == 1:
                data = data.reshape(-1, 1)
            if data.shape[0] != self.n_channels:
                if data.shape[1] == self.n_channels:
                    data = data.T

            # Create temporary Raw for processing
            ch_names = [f'EEG{i:02d}' for i in range(data.shape[0])]
            info = mne.create_info(
                ch_names=ch_names,
                sfreq=self.sample_rate,
                ch_types=['eeg'] * data.shape[0]
            )
            raw = mne.io.RawArray(data, info, verbose=False)

            # Apply ASR
            cleaned_raw = self._asr.transform(raw)
            cleaned_data = cleaned_raw.get_data()

            self.processing_active.emit(False)
            return cleaned_data

        except Exception as e:
            self.processing_active.emit(False)
            return data

    def reset(self) -> None:
        """Reset ASR state (requires recalibration)."""
        with self._lock:
            self._asr = None
            self._calibrated = False
            self._calibration_data = []

    def set_cutoff(self, cutoff: float) -> None:
        """
        Update ASR cutoff parameter.

        Note: Requires recalibration after changing.
        """
        self.cutoff = cutoff
        self.reset()

    def set_window_seconds(self, seconds: float) -> None:
        """
        Update calibration window duration.

        Note: Requires recalibration after changing.
        """
        self.window_seconds = max(10.0, min(30.0, seconds))
        self._calibration_target_samples = int(
            self.sample_rate * self.window_seconds
        )
        self.reset()
