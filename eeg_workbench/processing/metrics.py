"""
Cognitive Metrics - Compute mental workload indicators from EEG.

Metrics:
- Engagement: Beta / (Alpha + Theta)
- Focus: (Beta - Theta) / Alpha
- Relaxation: Alpha / Beta
"""

import numpy as np
from typing import Dict, Optional
from collections import deque
from .fft_analysis import compute_band_powers


class CognitiveMetrics:
    """
    Compute and track cognitive metrics over time.
    """

    def __init__(
        self,
        sample_rate: float,
        window_seconds: float = 2.0,
        history_seconds: float = 60.0
    ):
        """
        Initialize cognitive metrics calculator.

        Args:
            sample_rate: EEG sampling rate in Hz
            window_seconds: Analysis window for FFT
            history_seconds: How much history to keep
        """
        self.sample_rate = sample_rate
        self.window_seconds = window_seconds
        self.history_seconds = history_seconds

        # History (store up to history_seconds at 5Hz update rate)
        max_len = int(history_seconds * 5)
        self._history = {
            'engagement': deque(maxlen=max_len),
            'focus': deque(maxlen=max_len),
            'relaxation': deque(maxlen=max_len),
            'time': deque(maxlen=max_len),
        }

        self._start_time: Optional[float] = None

    def compute(self, data: np.ndarray) -> Dict[str, float]:
        """
        Compute cognitive metrics from EEG data.

        Args:
            data: EEG data array (channels x samples)

        Returns:
            Dict with 'engagement', 'focus', 'relaxation' values (0-1)
        """
        if data.shape[1] < 100:
            return {'engagement': 0.5, 'focus': 0.5, 'relaxation': 0.5}

        # Compute band powers
        bands = {
            'theta': (4, 8),
            'alpha': (8, 13),
            'beta': (13, 30),
        }

        band_powers = {'theta': 0.0, 'alpha': 0.0, 'beta': 0.0}
        n_channels = min(19, data.shape[0])

        for ch in range(n_channels):
            ch_data = data[ch, :]
            ch_powers = compute_band_powers(ch_data, self.sample_rate, bands)
            for name in band_powers:
                band_powers[name] += ch_powers.get(name, 0)

        # Average across channels
        for name in band_powers:
            band_powers[name] /= n_channels

        theta = band_powers['theta']
        alpha = band_powers['alpha']
        beta = band_powers['beta']

        # Compute metrics (with small epsilon to avoid division by zero)
        eps = 1e-6

        # Engagement: Beta / (Alpha + Theta)
        engagement = beta / (alpha + theta + eps)

        # Focus: (Beta - Theta) / Alpha
        focus = (beta - theta) / (alpha + eps)

        # Relaxation: Alpha / Beta
        relaxation = alpha / (beta + eps)

        # Normalize to 0-1 range
        engagement = float(np.clip(engagement / 2.0, 0, 1))
        focus = float(np.clip((focus + 1) / 2.0, 0, 1))
        relaxation = float(np.clip(relaxation / 2.0, 0, 1))

        return {
            'engagement': engagement,
            'focus': focus,
            'relaxation': relaxation,
        }

    def update(self, data: np.ndarray, current_time: float) -> Dict[str, float]:
        """
        Compute metrics and update history.

        Args:
            data: EEG data array
            current_time: Current timestamp

        Returns:
            Computed metrics
        """
        if self._start_time is None:
            self._start_time = current_time

        metrics = self.compute(data)

        # Update history
        relative_time = current_time - self._start_time
        self._history['time'].append(relative_time)
        self._history['engagement'].append(metrics['engagement'])
        self._history['focus'].append(metrics['focus'])
        self._history['relaxation'].append(metrics['relaxation'])

        return metrics

    def get_history(self) -> Dict[str, np.ndarray]:
        """
        Get metrics history as numpy arrays.

        Returns:
            Dict with 'time', 'engagement', 'focus', 'relaxation' arrays
        """
        return {
            'time': np.array(self._history['time']),
            'engagement': np.array(self._history['engagement']),
            'focus': np.array(self._history['focus']),
            'relaxation': np.array(self._history['relaxation']),
        }

    def reset(self) -> None:
        """Clear all history."""
        for key in self._history:
            self._history[key].clear()
        self._start_time = None

    @staticmethod
    def get_band_powers(data: np.ndarray, sample_rate: float) -> Dict[str, float]:
        """
        Get all standard EEG band powers.

        Args:
            data: EEG data
            sample_rate: Sampling rate

        Returns:
            Dict of band powers
        """
        from ..config.settings import FREQ_BANDS
        return compute_band_powers(data, sample_rate, FREQ_BANDS)
