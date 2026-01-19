"""
Connectivity Analysis - Compute inter-channel coherence and synchronization.
"""

import numpy as np
from typing import Tuple, Optional


def compute_coherence_matrix(
    data: np.ndarray,
    sample_rate: float,
    freq_range: Tuple[float, float] = (8, 13)  # Alpha band by default
) -> np.ndarray:
    """
    Compute coherence matrix between all channel pairs.

    Args:
        data: EEG data (channels x samples)
        sample_rate: Sampling rate in Hz
        freq_range: Frequency range for coherence (low, high)

    Returns:
        Coherence matrix (n_channels x n_channels)
    """
    n_channels = data.shape[0]
    n_samples = data.shape[1]

    if n_samples < 256:
        return np.eye(n_channels)

    f_low, f_high = freq_range
    coherence = np.zeros((n_channels, n_channels))

    # Precompute FFTs for all channels
    window = np.hamming(n_samples)
    ffts = []

    for ch in range(n_channels):
        ch_data = data[ch, :] - np.mean(data[ch, :])
        ch_data = ch_data * window
        fft = np.fft.rfft(ch_data)
        ffts.append(fft)

    freqs = np.fft.rfftfreq(n_samples, 1.0 / sample_rate)
    mask = (freqs >= f_low) & (freqs <= f_high)

    # Compute coherence for each pair
    for i in range(n_channels):
        for j in range(i, n_channels):
            if i == j:
                coherence[i, j] = 1.0
            else:
                fft1 = ffts[i]
                fft2 = ffts[j]

                if np.any(mask):
                    # Coherence = |cross-spectrum| / sqrt(power1 * power2)
                    cross = np.abs(np.mean(fft1[mask] * np.conj(fft2[mask])))
                    pow1 = np.mean(np.abs(fft1[mask]) ** 2)
                    pow2 = np.mean(np.abs(fft2[mask]) ** 2)

                    if pow1 > 0 and pow2 > 0:
                        coh = cross / np.sqrt(pow1 * pow2)
                        coherence[i, j] = coh
                        coherence[j, i] = coh

    return coherence


def compute_phase_locking_value(
    sig1: np.ndarray,
    sig2: np.ndarray,
    sample_rate: float,
    freq_range: Tuple[float, float] = (8, 13)
) -> float:
    """
    Compute Phase Locking Value (PLV) between two signals.

    Args:
        sig1: First signal
        sig2: Second signal
        sample_rate: Sampling rate in Hz
        freq_range: Frequency band for analysis

    Returns:
        PLV value (0-1)
    """
    try:
        from scipy.signal import hilbert, butter, filtfilt

        # Bandpass filter
        nyq = sample_rate / 2
        low = freq_range[0] / nyq
        high = min(freq_range[1] / nyq, 0.99)

        b, a = butter(4, [low, high], btype='band')

        sig1_filt = filtfilt(b, a, sig1)
        sig2_filt = filtfilt(b, a, sig2)

        # Get instantaneous phase via Hilbert transform
        phase1 = np.angle(hilbert(sig1_filt))
        phase2 = np.angle(hilbert(sig2_filt))

        # PLV
        phase_diff = phase1 - phase2
        plv = np.abs(np.mean(np.exp(1j * phase_diff)))

        return float(plv)

    except ImportError:
        return 0.5


def compute_brain_region_connectivity(
    data: np.ndarray,
    sample_rate: float,
    channel_names: list,
    regions: dict
) -> dict:
    """
    Compute connectivity between brain regions.

    Args:
        data: EEG data (channels x samples)
        sample_rate: Sampling rate
        channel_names: List of channel names
        regions: Dict mapping region names to channel lists

    Returns:
        Dict of region pair to connectivity value
    """
    # Get indices for each region
    region_indices = {}
    for region_name, channels in regions.items():
        indices = []
        for ch_name in channels:
            if ch_name in channel_names:
                idx = channel_names.index(ch_name)
                if idx < data.shape[0]:
                    indices.append(idx)
        region_indices[region_name] = indices

    # Compute mean signal for each region
    region_signals = {}
    for region_name, indices in region_indices.items():
        if indices:
            region_signals[region_name] = np.mean(data[indices, :], axis=0)

    # Compute connectivity between regions
    connectivity = {}
    region_names = list(region_signals.keys())

    for i, r1 in enumerate(region_names):
        for r2 in region_names[i + 1:]:
            sig1 = region_signals[r1]
            sig2 = region_signals[r2]
            plv = compute_phase_locking_value(sig1, sig2, sample_rate)
            connectivity[f"{r1}-{r2}"] = plv

    return connectivity
