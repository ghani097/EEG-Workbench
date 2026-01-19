"""
ASR Calibration Manager - Handles calibration workflow and state.
"""

import numpy as np
from typing import Optional, Callable
from enum import Enum


class CalibrationState(Enum):
    """ASR calibration state."""
    IDLE = "idle"
    COLLECTING = "collecting"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class ASRCalibrationManager:
    """
    Manages ASR calibration workflow.

    Provides a higher-level interface for calibration with
    callbacks for UI integration.
    """

    def __init__(
        self,
        sample_rate: float,
        n_channels: int,
        calibration_seconds: float = 15.0
    ):
        """
        Initialize calibration manager.

        Args:
            sample_rate: EEG sampling rate
            n_channels: Number of channels
            calibration_seconds: Target calibration duration
        """
        self.sample_rate = sample_rate
        self.n_channels = n_channels
        self.calibration_seconds = calibration_seconds

        self._state = CalibrationState.IDLE
        self._data_buffer = []
        self._samples_collected = 0
        self._target_samples = int(sample_rate * calibration_seconds)

        # Callbacks
        self._on_progress: Optional[Callable[[float], None]] = None
        self._on_complete: Optional[Callable[[], None]] = None
        self._on_failed: Optional[Callable[[str], None]] = None

    @property
    def state(self) -> CalibrationState:
        """Current calibration state."""
        return self._state

    @property
    def progress(self) -> float:
        """Calibration progress (0.0 to 1.0)."""
        if self._target_samples <= 0:
            return 0.0
        return min(1.0, self._samples_collected / self._target_samples)

    @property
    def seconds_remaining(self) -> float:
        """Estimated seconds until calibration complete."""
        samples_remaining = max(0, self._target_samples - self._samples_collected)
        return samples_remaining / self.sample_rate

    def set_callbacks(
        self,
        on_progress: Optional[Callable[[float], None]] = None,
        on_complete: Optional[Callable[[], None]] = None,
        on_failed: Optional[Callable[[str], None]] = None
    ) -> None:
        """Set callback functions for calibration events."""
        self._on_progress = on_progress
        self._on_complete = on_complete
        self._on_failed = on_failed

    def start(self) -> bool:
        """
        Start calibration collection.

        Returns:
            True if started, False if already in progress
        """
        if self._state == CalibrationState.COLLECTING:
            return False

        self._state = CalibrationState.COLLECTING
        self._data_buffer = []
        self._samples_collected = 0
        return True

    def add_data(self, data: np.ndarray) -> bool:
        """
        Add data to calibration buffer.

        Args:
            data: EEG data (channels x samples)

        Returns:
            True if calibration complete
        """
        if self._state != CalibrationState.COLLECTING:
            return False

        # Store data
        self._data_buffer.append(data.copy())
        self._samples_collected += data.shape[1] if data.ndim == 2 else 1

        # Update progress
        if self._on_progress:
            self._on_progress(self.progress)

        # Check completion
        if self._samples_collected >= self._target_samples:
            self._state = CalibrationState.PROCESSING
            return True

        return False

    def get_calibration_data(self) -> Optional[np.ndarray]:
        """
        Get concatenated calibration data.

        Returns:
            Calibration data array or None if not ready
        """
        if not self._data_buffer:
            return None

        return np.concatenate(self._data_buffer, axis=1)

    def mark_complete(self) -> None:
        """Mark calibration as successfully complete."""
        self._state = CalibrationState.READY
        self._data_buffer = []  # Free memory
        if self._on_complete:
            self._on_complete()

    def mark_failed(self, error: str) -> None:
        """Mark calibration as failed."""
        self._state = CalibrationState.FAILED
        self._data_buffer = []
        if self._on_failed:
            self._on_failed(error)

    def reset(self) -> None:
        """Reset to idle state."""
        self._state = CalibrationState.IDLE
        self._data_buffer = []
        self._samples_collected = 0

    def cancel(self) -> None:
        """Cancel ongoing calibration."""
        self.reset()
