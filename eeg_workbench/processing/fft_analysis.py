"""
FFT Analysis - Frequency domain analysis for EEG signals.
"""

import numpy as np
from typing import Dict, Optional, Tuple
from ..config.settings import FREQ_BANDS


def compute_psd(
    data: np.ndarray,
    sample_rate: float,
    window: str = 'hamming'
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute Power Spectral Density using FFT.

    Args:
        data: 1D signal array
        sample_rate: Sampling rate in Hz
        window: Window function ('hamming', 'hanning', 'blackman')

    Returns:
        Tuple of (frequencies, psd)
    """
    n = len(data)

    # Remove DC
    data = data - np.mean(data)

    # Apply window
    if window == 'hamming':
        w = np.hamming(n)
    elif window == 'hanning':
        w = np.hanning(n)
    elif window == 'blackman':
        w = np.blackman(n)
    else:
        w = np.ones(n)

    windowed = data * w

    # FFT
    fft_vals = np.fft.rfft(windowed)
    freqs = np.fft.rfftfreq(n, 1.0 / sample_rate)

    # Power spectral density (V^2/Hz)
    psd = (np.abs(fft_vals) ** 2) / n

    # Correct for one-sided spectrum
    psd[1:-1] *= 2

    return freqs, psd


def compute_band_powers(
    data: np.ndarray,
    sample_rate: float,
    bands: Optional[Dict[str, Tuple[float, float]]] = None
) -> Dict[str, float]:
    """
    Compute power in each frequency band.

    Args:
        data: 1D or 2D signal array (channels x samples for 2D)
        sample_rate: Sampling rate in Hz
        bands: Dict mapping band names to (low, high) frequency tuples

    Returns:
        Dict mapping band names to power values
    """
    if bands is None:
        bands = FREQ_BANDS

    if data.ndim == 2:
        # Multi-channel: average across channels
        n_channels = data.shape[0]
        all_powers = {name: 0.0 for name in bands}

        for ch in range(n_channels):
            ch_powers = compute_band_powers(data[ch], sample_rate, bands)
            for name, power in ch_powers.items():
                all_powers[name] += power

        for name in all_powers:
            all_powers[name] /= n_channels

        return all_powers

    # Single channel
    freqs, psd = compute_psd(data, sample_rate)

    band_powers = {}
    for band_name, (f_low, f_high) in bands.items():
        mask = (freqs >= f_low) & (freqs <= f_high)
        if np.any(mask):
            band_powers[band_name] = float(np.mean(psd[mask]))
        else:
            band_powers[band_name] = 0.0

    return band_powers


def compute_band_power_timeseries(
    data: np.ndarray,
    sample_rate: float,
    window_samples: int = 256,
    step_samples: int = 64,
    bands: Optional[Dict[str, Tuple[float, float]]] = None
) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
    """
    Compute band powers over time using sliding window.

    Args:
        data: 1D signal array
        sample_rate: Sampling rate in Hz
        window_samples: FFT window size
        step_samples: Step size between windows
        bands: Frequency band definitions

    Returns:
        Tuple of (time_points, band_power_timeseries)
    """
    if bands is None:
        bands = FREQ_BANDS

    n_samples = len(data)
    n_windows = (n_samples - window_samples) // step_samples + 1

    if n_windows <= 0:
        times = np.array([0.0])
        return times, {name: np.array([0.0]) for name in bands}

    times = np.arange(n_windows) * step_samples / sample_rate
    band_series = {name: np.zeros(n_windows) for name in bands}

    for i in range(n_windows):
        start = i * step_samples
        end = start + window_samples
        window_data = data[start:end]

        powers = compute_band_powers(window_data, sample_rate, bands)
        for name, power in powers.items():
            band_series[name][i] = power

    return times, band_series


def compute_relative_band_powers(
    band_powers: Dict[str, float]
) -> Dict[str, float]:
    """
    Convert absolute band powers to relative (percentage) powers.

    Args:
        band_powers: Dict of band name to absolute power

    Returns:
        Dict of band name to relative power (0-1)
    """
    total = sum(band_powers.values())
    if total <= 0:
        return {name: 0.0 for name in band_powers}

    return {name: power / total for name, power in band_powers.items()}


def compute_channel_band_powers(
    data: np.ndarray,
    sample_rate: float,
    bands: Optional[Dict[str, Tuple[float, float]]] = None
) -> Dict[str, np.ndarray]:
    """
    Compute band powers for each channel separately.

    Args:
        data: 2D signal array (channels x samples)
        sample_rate: Sampling rate in Hz
        bands: Dict mapping band names to (low, high) frequency tuples

    Returns:
        Dict mapping band names to arrays of per-channel power values
    """
    if bands is None:
        bands = FREQ_BANDS

    if data.ndim == 1:
        data = data.reshape(1, -1)

    n_channels = data.shape[0]
    channel_powers = {name: np.zeros(n_channels) for name in bands}

    for ch in range(n_channels):
        ch_powers = compute_band_powers(data[ch], sample_rate, bands)
        for name, power in ch_powers.items():
            channel_powers[name][ch] = power

    return channel_powers
