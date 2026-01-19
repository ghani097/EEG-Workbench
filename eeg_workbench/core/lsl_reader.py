"""
LSL Reader - Background thread for reading LSL stream data.

Pulls samples from an LSL stream into a SignalBuffer with
automatic sampling rate estimation and thread-safe operation.
"""

import time
import math
import threading
from typing import Optional, Union
import numpy as np

try:
    from PyQt5 import QtCore
except ImportError:
    try:
        from PyQt6 import QtCore
    except ImportError:
        from PySide6 import QtCore

# pylsl is optional - only needed at runtime when connecting
PYLSL_AVAILABLE = False
StreamInlet = None
resolve_byprop = None
try:
    from pylsl import StreamInlet, resolve_byprop
    PYLSL_AVAILABLE = True
except ImportError:
    pass

from .signal_buffer import SignalBuffer


class LSLReader(QtCore.QObject):
    """
    Background LSL stream reader with Qt signal integration.

    Emits signals when data is available for UI updates.
    """

    # Signals
    data_ready = QtCore.pyqtSignal(np.ndarray, float)  # data, timestamp
    connection_lost = QtCore.pyqtSignal()
    sampling_rate_estimated = QtCore.pyqtSignal(float)

    def __init__(
        self,
        stream_name: str = None,
        buffer: SignalBuffer = None,
        buffer_seconds: float = 60.0,
        parent: Optional[QtCore.QObject] = None
    ):
        """
        Initialize the LSL reader.

        Args:
            stream_name: Name of the LSL stream to connect to
            buffer: External SignalBuffer to use (optional)
            buffer_seconds: Total buffer duration in seconds (if creating buffer)
            parent: Qt parent object
        """
        super().__init__(parent)

        if not PYLSL_AVAILABLE:
            raise RuntimeError("pylsl is required. Install with `pip install pylsl`.")

        self.stream_name = stream_name
        self.buffer_seconds = max(1.0, float(buffer_seconds))
        self.inlet: Optional[StreamInlet] = None
        self._stream_info = None

        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

        # Sampling rate
        self._nominal_rate: Optional[float] = None
        self._estimated_rate: Optional[float] = None

        # Buffer (can be provided externally or created internally)
        self._buffer: Optional[SignalBuffer] = buffer
        self._external_buffer = buffer is not None

        # Channel info
        self._n_channels: int = 0

    def start(self) -> None:
        """Start reading from the LSL stream."""
        if not PYLSL_AVAILABLE:
            raise RuntimeError("pylsl is required. Install with `pip install pylsl`.")

        self._stop.clear()

        # Resolve stream by name
        print(f"Resolving LSL stream: {self.stream_name}")
        streams = resolve_byprop('name', self.stream_name, timeout=5.0)
        if not streams:
            raise RuntimeError(f"No LSL stream found with name: {self.stream_name}")

        self._stream_info = streams[0]
        self._n_channels = self._stream_info.channel_count()
        self._nominal_rate = self._stream_info.nominal_srate()
        self._estimated_rate = self._nominal_rate if self._nominal_rate > 0 else None

        # Create inlet with recovery enabled
        max_buf = int(max(2, math.ceil(self.buffer_seconds * 2)))
        self.inlet = StreamInlet(
            self._stream_info,
            max_buflen=max_buf,
            max_chunklen=0,
            recover=True,
        )

        # Start background thread
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop reading from the LSL stream."""
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None

        if self.inlet is not None:
            try:
                self.inlet.close_stream()
            except Exception:
                pass
            self.inlet = None

    def _ensure_buffer(self) -> None:
        """Create buffer once we have a sample rate (if not using external buffer)."""
        if self._external_buffer:
            return  # Using external buffer

        sr = self._estimated_rate or 250.0
        if self._buffer is None:
            self._buffer = SignalBuffer(
                n_channels=self._n_channels,
                sample_rate=sr,
                buffer_seconds=self.buffer_seconds
            )

    def _run(self) -> None:
        """Background thread main loop."""
        assert self.inlet is not None

        n_channels = self._n_channels
        t0 = time.perf_counter()
        samples_seen = 0

        while not self._stop.is_set():
            try:
                # Pull chunk of samples
                chunk, timestamps = self.inlet.pull_chunk(
                    timeout=0.0,
                    max_samples=256
                )
            except Exception:
                chunk, timestamps = [], []

            if chunk:
                arr = np.asarray(chunk, dtype=np.float64)

                # Ensure shape (N, channels) then transpose to (channels, N)
                if arr.ndim == 1:
                    arr = arr[:, np.newaxis]
                if arr.shape[1] != n_channels:
                    try:
                        arr = arr.reshape(-1, n_channels)
                    except ValueError:
                        continue

                arr = arr.T  # Now (channels, samples)

                # Estimate sample rate if unknown
                if self._estimated_rate is None:
                    samples_seen += arr.shape[1]
                    elapsed = time.perf_counter() - t0
                    if elapsed > 1.0 and samples_seen > 0:
                        self._estimated_rate = samples_seen / elapsed
                        self.sampling_rate_estimated.emit(self._estimated_rate)

                # Ensure buffer exists
                self._ensure_buffer()

                # Append to buffer
                if self._buffer is not None:
                    self._buffer.append(arr)

                    # Emit signal with latest data
                    timestamp = timestamps[-1] if timestamps else time.time()
                    self.data_ready.emit(arr, timestamp)
            else:
                # Avoid hot loop when no data
                time.sleep(0.005)

    def get_window(self, seconds: float) -> Optional[np.ndarray]:
        """
        Get the last N seconds of data from the buffer.

        Args:
            seconds: Duration of window

        Returns:
            Array of shape (n_channels, n_samples) or None
        """
        if self._buffer is None:
            return None
        return self._buffer.get_window(seconds)

    def get_latest_sample(self) -> Optional[np.ndarray]:
        """Get the most recent sample."""
        if self._buffer is None:
            return None
        return self._buffer.get_latest_sample()

    def get_calibration_data(self, seconds: float = 20.0) -> Optional[np.ndarray]:
        """Get data for ASR calibration."""
        if self._buffer is None:
            return None
        return self._buffer.get_calibration_data(seconds)

    @property
    def sample_rate(self) -> Optional[float]:
        """Current estimated or nominal sample rate."""
        return self._estimated_rate

    @property
    def buffer(self) -> Optional[SignalBuffer]:
        """Access to the underlying buffer."""
        return self._buffer

    @property
    def is_running(self) -> bool:
        """Whether the reader is currently active."""
        return self._thread is not None and self._thread.is_alive()

    @property
    def n_channels(self) -> int:
        """Number of channels in the stream."""
        return self._n_channels
