"""
Signal Buffer - Thread-safe circular buffer for EEG data.

Supports:
- Efficient circular buffer operations
- ASR calibration data extraction
- Multiple access patterns (window, latest, calibration)
"""

import numpy as np
import threading
from typing import Optional, Tuple
import math


class SignalBuffer:
    """
    Thread-safe circular buffer for multi-channel signal data.

    Designed for real-time EEG with ASR integration support.
    """

    def __init__(
        self,
        n_channels: int,
        sample_rate: float,
        buffer_seconds: float = 60.0
    ):
        """
        Initialize the signal buffer.

        Args:
            n_channels: Number of channels
            sample_rate: Sampling rate in Hz
            buffer_seconds: Total buffer duration in seconds
        """
        self.n_channels = n_channels
        self.sample_rate = max(1.0, float(sample_rate))
        self.buffer_seconds = max(1.0, float(buffer_seconds))

        # Calculate buffer size
        self.buffer_samples = int(math.ceil(self.sample_rate * self.buffer_seconds))

        # Initialize buffer with NaN (empty)
        self._buf = np.full(
            (n_channels, self.buffer_samples),
            np.nan,
            dtype=np.float64
        )
        self._write_idx = 0
        self._samples_written = 0
        self._lock = threading.Lock()

        # Latest sample cache
        self._latest_sample: Optional[np.ndarray] = None

    def append(self, data: np.ndarray) -> None:
        """
        Append data to the buffer.

        Args:
            data: Array of shape (n_channels, n_samples) or (n_samples, n_channels)
        """
        # Ensure correct shape (channels x samples)
        if data.ndim == 1:
            data = data[:, np.newaxis]

        if data.shape[0] != self.n_channels:
            # Try transposing
            if data.shape[1] == self.n_channels:
                data = data.T
            else:
                # Reshape if possible
                try:
                    data = data.reshape(self.n_channels, -1)
                except ValueError:
                    return

        n_samples = data.shape[1]

        with self._lock:
            # Write with wrap-around
            end = self._write_idx + n_samples
            cap = self.buffer_samples

            if end <= cap:
                self._buf[:, self._write_idx:end] = data
            else:
                # Wrap around
                first = cap - self._write_idx
                self._buf[:, self._write_idx:cap] = data[:, :first]
                self._buf[:, 0:end - cap] = data[:, first:]

            self._write_idx = end % cap
            self._samples_written += n_samples
            self._latest_sample = data[:, -1].copy()

    def get_window(self, seconds: float) -> Optional[np.ndarray]:
        """
        Get the last N seconds of data.

        Args:
            seconds: Duration of window in seconds

        Returns:
            Array of shape (n_channels, n_samples) or None if no data
        """
        with self._lock:
            if self._samples_written == 0:
                return None

            n_needed = int(min(
                self.buffer_samples,
                max(2, seconds * self.sample_rate)
            ))

            # Limit to available data
            n_needed = min(n_needed, self._samples_written)

            w = self._write_idx

            if n_needed <= w:
                data = self._buf[:, w - n_needed:w]
            else:
                # Wrap around read
                first = n_needed - w
                part1 = self._buf[:, -first:]
                part2 = self._buf[:, :w]
                data = np.concatenate([part1, part2], axis=1)

            return data.copy()

    def get_calibration_data(self, seconds: float = 20.0) -> Optional[np.ndarray]:
        """
        Get data for ASR calibration (oldest stable data in buffer).

        Args:
            seconds: Duration of calibration window

        Returns:
            Array of shape (n_channels, n_samples) or None
        """
        return self.get_window(seconds)

    def get_asr_input_window(self, seconds: float = 1.0) -> Optional[np.ndarray]:
        """
        Get the most recent data for ASR processing.

        Args:
            seconds: Duration of processing window

        Returns:
            Array of shape (n_channels, n_samples) or None
        """
        return self.get_window(seconds)

    def get_latest_sample(self) -> Optional[np.ndarray]:
        """
        Get the most recent sample.

        Returns:
            Array of shape (n_channels,) or None
        """
        with self._lock:
            if self._latest_sample is None:
                return None
            return self._latest_sample.copy()

    @property
    def samples_available(self) -> int:
        """Number of samples currently in buffer."""
        with self._lock:
            return min(self._samples_written, self.buffer_samples)

    @property
    def seconds_available(self) -> float:
        """Seconds of data currently in buffer."""
        return self.samples_available / self.sample_rate

    @property
    def is_full(self) -> bool:
        """Whether buffer has wrapped around."""
        with self._lock:
            return self._samples_written >= self.buffer_samples

    def clear(self) -> None:
        """Clear all data in the buffer."""
        with self._lock:
            self._buf.fill(np.nan)
            self._write_idx = 0
            self._samples_written = 0
            self._latest_sample = None
