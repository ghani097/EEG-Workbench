"""
Signal Filtering - FIR bandpass filter design and application.
"""

import numpy as np
from typing import Optional, Tuple


def design_fir_bandpass(
    low_freq: float,
    high_freq: float,
    sample_rate: float,
    numtaps: int = 129
) -> Optional[np.ndarray]:
    """
    Design a FIR bandpass filter using windowed-sinc method.

    Args:
        low_freq: Low cutoff frequency (Hz)
        high_freq: High cutoff frequency (Hz)
        sample_rate: Sampling rate (Hz)
        numtaps: Number of filter taps (odd recommended)

    Returns:
        Filter coefficients or None if invalid parameters
    """
    if high_freq <= low_freq or sample_rate <= 0 or high_freq >= sample_rate / 2:
        return None

    nyquist = sample_rate / 2

    def lowpass(fc: float) -> np.ndarray:
        """Create lowpass filter kernel."""
        fc_n = float(fc) / nyquist
        fc_n = max(1e-6, min(0.999, fc_n))

        n = np.arange(numtaps) - (numtaps - 1) / 2
        # Avoid division by zero at center
        n[n == 0] = 1e-10

        h = 2 * fc_n * np.sinc(2 * fc_n * n)
        h[numtaps // 2] = 2 * fc_n  # Fix center sample

        # Apply Hamming window
        w = np.hamming(numtaps)
        h *= w

        # Normalize
        h /= np.sum(h)
        return h

    # Bandpass = highpass(low) + lowpass(high)
    # Using spectral inversion: bandpass = lowpass(high) - lowpass(low)
    h = lowpass(high_freq) - lowpass(low_freq)

    # Remove DC
    h -= np.mean(h)

    # Normalize for unity gain in passband
    s = np.sum(np.abs(h))
    if s > 0:
        h /= s

    return h


def bandpass_filter(
    data: np.ndarray,
    fir_taps: np.ndarray,
    axis: int = -1
) -> np.ndarray:
    """
    Apply FIR bandpass filter to data.

    Args:
        data: Input data array
        fir_taps: Filter coefficients from design_fir_bandpass
        axis: Axis along which to filter

    Returns:
        Filtered data array
    """
    # Use reflect padding to reduce edge effects
    pad_len = len(fir_taps) // 2

    if data.ndim == 1:
        # Pad signal
        padded = np.pad(data, pad_len, mode='reflect')
        # Convolve
        filtered = np.convolve(padded, fir_taps, mode='same')
        # Remove padding
        return filtered[pad_len:-pad_len]

    elif data.ndim == 2:
        # Filter each channel
        result = np.zeros_like(data)
        if axis == -1 or axis == 1:
            for i in range(data.shape[0]):
                padded = np.pad(data[i], pad_len, mode='reflect')
                filtered = np.convolve(padded, fir_taps, mode='same')
                result[i] = filtered[pad_len:-pad_len]
        else:
            for i in range(data.shape[1]):
                padded = np.pad(data[:, i], pad_len, mode='reflect')
                filtered = np.convolve(padded, fir_taps, mode='same')
                result[:, i] = filtered[pad_len:-pad_len]
        return result

    else:
        raise ValueError(f"Unsupported data dimensions: {data.ndim}")


def notch_filter(
    data: np.ndarray,
    notch_freq: float,
    sample_rate: float,
    bandwidth: float = 2.0
) -> np.ndarray:
    """
    Apply a notch filter to remove line noise.

    Args:
        data: Input data (channels x samples)
        notch_freq: Center frequency to notch (Hz)
        sample_rate: Sampling rate (Hz)
        bandwidth: Width of notch (Hz)

    Returns:
        Filtered data
    """
    try:
        from scipy.signal import iirnotch, filtfilt

        Q = notch_freq / bandwidth
        b, a = iirnotch(notch_freq, Q, sample_rate)

        if data.ndim == 1:
            return filtfilt(b, a, data)
        else:
            result = np.zeros_like(data)
            for i in range(data.shape[0]):
                result[i] = filtfilt(b, a, data[i])
            return result

    except ImportError:
        # scipy not available, return unfiltered
        return data


class RealTimeFilter:
    """
    Real-time bandpass filter for streaming EEG data.
    Maintains state across processing blocks for seamless filtering.
    """

    def __init__(
        self,
        sample_rate: float,
        n_channels: int,
        low_freq: float = 1.0,
        high_freq: float = 50.0,
        numtaps: int = 129
    ):
        """
        Initialize real-time filter.

        Args:
            sample_rate: Sampling rate in Hz
            n_channels: Number of channels
            low_freq: Low cutoff frequency (Hz)
            high_freq: High cutoff frequency (Hz)
            numtaps: Number of filter taps
        """
        self.sample_rate = sample_rate
        self.n_channels = n_channels
        self.numtaps = numtaps

        # Design filter
        self.fir_taps = design_fir_bandpass(
            low_freq, high_freq, sample_rate, numtaps
        )

        # State buffer for overlap-add filtering
        self.overlap = numtaps - 1
        self.buffer = np.zeros((n_channels, self.overlap))
        self.initialized = False

    def process(self, data: np.ndarray) -> np.ndarray:
        """
        Process a block of data through the filter.

        Args:
            data: Input data (channels x samples) or (samples,)

        Returns:
            Filtered data with same shape as input
        """
        if self.fir_taps is None:
            return data

        # Handle 1D input
        if data.ndim == 1:
            data = data.reshape(1, -1)
            squeeze_output = True
        else:
            squeeze_output = False

        n_samples = data.shape[1]

        # Skip filtering if data is too small
        if n_samples < self.numtaps:
            return data

        # Prepend buffer for continuity
        if self.initialized:
            extended = np.hstack([self.buffer, data])
        else:
            # First call - use reflection padding
            pad_len = min(self.overlap, n_samples)
            extended = np.hstack([data[:, :pad_len][:, ::-1], data])
            self.initialized = True

        # Filter using scipy for proper handling
        from scipy.ndimage import convolve1d
        filtered = np.zeros_like(extended)
        for ch in range(self.n_channels):
            filtered[ch] = convolve1d(extended[ch], self.fir_taps, mode='reflect')

        # Save state for next block
        self.buffer = data[:, -self.overlap:] if n_samples >= self.overlap else data

        # Extract valid output (remove overlap region)
        output = filtered[:, self.overlap:]

        # Ensure output matches input size
        if output.shape[1] > n_samples:
            output = output[:, :n_samples]
        elif output.shape[1] < n_samples:
            # Pad with zeros if needed
            pad = np.zeros((self.n_channels, n_samples - output.shape[1]))
            output = np.hstack([output, pad])

        if squeeze_output:
            output = output.squeeze()

        return output

    def reset(self):
        """Reset filter state."""
        self.buffer = np.zeros((self.n_channels, self.overlap))
        self.initialized = False
