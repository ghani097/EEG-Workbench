"""
EEG Data Validator - Checks if incoming LSL data resembles real EEG.

Evaluates multiple characteristics of the signal to determine how closely
it matches expected EEG properties.
"""

import numpy as np
from typing import Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """Result of EEG data validation."""
    overall_score: float  # 0-100 percentage resemblance to EEG
    is_likely_eeg: bool  # True if score > 70%
    details: Dict[str, float]  # Individual criterion scores
    warnings: list  # List of warning messages
    summary: str  # Human-readable summary


class EEGValidator:
    """
    Validates whether incoming data resembles real EEG signals.

    Checks multiple criteria:
    - Amplitude range (typical EEG: -100 to +100 µV)
    - Frequency content (dominant power in physiological bands)
    - 1/f spectral slope (pink noise characteristic)
    - Channel correlation (spatial patterns)
    - Temporal dynamics (stationarity)
    """

    # Expected EEG characteristics
    TYPICAL_AMPLITUDE_UV = (-200, 200)  # Typical EEG amplitude range in µV
    TYPICAL_AMPLITUDE_RAW = (-0.0002, 0.0002)  # If in Volts
    EEG_FREQ_RANGE = (0.5, 50)  # Physiological EEG range

    def __init__(self, sample_rate: float = 250.0):
        self.sample_rate = sample_rate

    def validate(self, data: np.ndarray, duration_seconds: float = 5.0) -> ValidationResult:
        """
        Validate if data resembles EEG.

        Args:
            data: Shape (n_channels, n_samples) or (n_samples,)
            duration_seconds: Duration of data for validation

        Returns:
            ValidationResult with scores and details
        """
        if data.ndim == 1:
            data = data.reshape(1, -1)

        n_channels, n_samples = data.shape
        warnings = []
        details = {}

        # 1. Amplitude check (25% weight)
        amp_score, amp_warning = self._check_amplitude(data)
        details['amplitude'] = amp_score
        if amp_warning:
            warnings.append(amp_warning)

        # 2. Frequency content check (25% weight)
        freq_score, freq_warning = self._check_frequency_content(data)
        details['frequency_content'] = freq_score
        if freq_warning:
            warnings.append(freq_warning)

        # 3. Spectral slope (1/f) check (20% weight)
        slope_score, slope_warning = self._check_spectral_slope(data)
        details['spectral_slope'] = slope_score
        if slope_warning:
            warnings.append(slope_warning)

        # 4. Channel correlation check (15% weight)
        if n_channels > 1:
            corr_score, corr_warning = self._check_channel_correlation(data)
        else:
            corr_score = 70.0  # Single channel - assume moderate score
            corr_warning = "Single channel - cannot assess spatial patterns"
        details['channel_correlation'] = corr_score
        if corr_warning:
            warnings.append(corr_warning)

        # 5. Non-stationarity check (15% weight)
        stat_score, stat_warning = self._check_nonstationarity(data)
        details['temporal_dynamics'] = stat_score
        if stat_warning:
            warnings.append(stat_warning)

        # Weighted average
        weights = {
            'amplitude': 0.25,
            'frequency_content': 0.25,
            'spectral_slope': 0.20,
            'channel_correlation': 0.15,
            'temporal_dynamics': 0.15
        }

        overall_score = sum(details[k] * weights[k] for k in weights)
        is_likely_eeg = overall_score >= 70.0

        # Generate summary
        summary = self._generate_summary(overall_score, details, is_likely_eeg)

        return ValidationResult(
            overall_score=overall_score,
            is_likely_eeg=is_likely_eeg,
            details=details,
            warnings=warnings,
            summary=summary
        )

    def _check_amplitude(self, data: np.ndarray) -> Tuple[float, Optional[str]]:
        """Check if amplitude is within typical EEG range."""
        # Compute amplitude statistics
        data_range = np.ptp(data, axis=1)  # Peak-to-peak per channel
        mean_range = np.mean(data_range)
        max_val = np.max(np.abs(data))

        warning = None

        # Check if data might be in microvolts or volts
        if max_val < 0.001:  # Likely in Volts
            # Convert mental model to Volts
            typical_range = (self.TYPICAL_AMPLITUDE_RAW[1] - self.TYPICAL_AMPLITUDE_RAW[0])
            if mean_range > 0.001:  # > 1mV - too large
                score = max(0, 100 - (mean_range / 0.001) * 50)
                warning = f"Amplitude too large for EEG ({mean_range*1e6:.1f} µV peak-to-peak)"
            elif mean_range < 1e-6:  # < 1µV - too small
                score = max(0, (mean_range / 1e-6) * 50)
                warning = f"Amplitude very small ({mean_range*1e6:.3f} µV) - may be noise"
            else:
                # Good range - score based on how typical
                score = 100 - abs(np.log10(mean_range / 50e-6)) * 20
                score = max(0, min(100, score))
        else:  # Likely in microvolts or arbitrary units
            if mean_range > 500:  # Too large
                score = max(0, 100 - (mean_range / 500) * 30)
                warning = f"Amplitude large ({mean_range:.1f}) - may not be EEG"
            elif mean_range < 1:  # Too small
                score = max(0, mean_range * 50)
                warning = f"Amplitude very small ({mean_range:.3f}) - may be noise"
            else:
                # Reasonable range
                ideal_range = 50  # Typical EEG amplitude
                score = 100 - abs(np.log10(mean_range / ideal_range)) * 25
                score = max(0, min(100, score))

        return score, warning

    def _check_frequency_content(self, data: np.ndarray) -> Tuple[float, Optional[str]]:
        """Check if frequency content matches EEG characteristics."""
        n_channels = data.shape[0]
        n_samples = data.shape[1]

        # Compute average PSD across channels
        freqs = np.fft.rfftfreq(n_samples, 1.0 / self.sample_rate)
        avg_psd = np.zeros(len(freqs))

        for ch in range(n_channels):
            ch_data = data[ch] - np.mean(data[ch])
            fft_vals = np.fft.rfft(ch_data * np.hamming(n_samples))
            avg_psd += np.abs(fft_vals) ** 2
        avg_psd /= n_channels

        warning = None

        # Check power distribution
        # EEG should have: power in physiological bands, low power above 50Hz
        eeg_mask = (freqs >= 0.5) & (freqs <= 50)
        high_freq_mask = freqs > 50

        if np.sum(eeg_mask) > 0 and np.sum(high_freq_mask) > 0:
            eeg_power = np.mean(avg_psd[eeg_mask])
            high_power = np.mean(avg_psd[high_freq_mask])

            if eeg_power > 0:
                ratio = eeg_power / (high_power + 1e-10)

                if ratio > 10:  # Good - most power in EEG band
                    score = min(100, 70 + np.log10(ratio) * 10)
                elif ratio > 1:  # Acceptable
                    score = 50 + ratio * 5
                else:  # High frequency dominated - not EEG-like
                    score = max(0, ratio * 50)
                    warning = "High frequency content dominates - may not be EEG"
            else:
                score = 30
                warning = "Very low power in EEG frequency range"
        else:
            score = 50

        # Check for specific EEG bands
        alpha_mask = (freqs >= 8) & (freqs <= 13)
        beta_mask = (freqs >= 13) & (freqs <= 30)
        theta_mask = (freqs >= 4) & (freqs <= 8)

        band_powers = []
        if np.sum(alpha_mask) > 0:
            band_powers.append(np.mean(avg_psd[alpha_mask]))
        if np.sum(beta_mask) > 0:
            band_powers.append(np.mean(avg_psd[beta_mask]))
        if np.sum(theta_mask) > 0:
            band_powers.append(np.mean(avg_psd[theta_mask]))

        if len(band_powers) >= 2 and np.var(band_powers) > 0:
            # EEG typically has varying power across bands
            score = min(100, score + 10)

        return max(0, min(100, score)), warning

    def _check_spectral_slope(self, data: np.ndarray) -> Tuple[float, Optional[str]]:
        """
        Check for 1/f (pink noise) spectral characteristic.

        Real EEG typically shows a 1/f^beta slope where beta is around 1-2.
        """
        n_samples = data.shape[1]

        # Use first channel or average
        if data.shape[0] > 1:
            signal = np.mean(data, axis=0)
        else:
            signal = data[0]

        signal = signal - np.mean(signal)

        # Compute PSD
        freqs = np.fft.rfftfreq(n_samples, 1.0 / self.sample_rate)
        fft_vals = np.fft.rfft(signal * np.hamming(n_samples))
        psd = np.abs(fft_vals) ** 2

        # Fit slope in log-log space (1-40 Hz range)
        mask = (freqs >= 1) & (freqs <= 40)
        if np.sum(mask) < 5:
            return 50.0, "Insufficient data for spectral slope analysis"

        log_freqs = np.log10(freqs[mask])
        log_psd = np.log10(psd[mask] + 1e-20)

        # Linear regression
        try:
            slope, _ = np.polyfit(log_freqs, log_psd, 1)
        except:
            return 50.0, "Could not compute spectral slope"

        warning = None

        # EEG typically has slope between -1 and -2 (1/f to 1/f^2)
        if -2.5 <= slope <= -0.5:
            # Good 1/f characteristic
            score = 100 - abs(slope + 1.5) * 30  # Optimal around -1.5
            score = max(50, min(100, score))
        elif -0.5 < slope <= 0.5:
            # Too flat - white noise-like
            score = 30 + slope * 20
            warning = "Spectral slope too flat - may be white noise"
        elif slope < -2.5:
            # Too steep - over-filtered or not EEG
            score = max(0, 50 + (slope + 2.5) * 20)
            warning = "Spectral slope very steep - may be over-filtered"
        else:  # slope > 0.5
            # Positive slope - very unusual
            score = max(0, 30 - slope * 20)
            warning = "Unusual spectral characteristics - power increases with frequency"

        return score, warning

    def _check_channel_correlation(self, data: np.ndarray) -> Tuple[float, Optional[str]]:
        """
        Check spatial correlation between channels.

        EEG channels should show moderate correlation due to volume conduction,
        but not be identical (would indicate artifact) or completely uncorrelated.
        """
        n_channels = data.shape[0]
        if n_channels < 2:
            return 70.0, None

        # Compute correlation matrix
        try:
            corr_matrix = np.corrcoef(data)
        except:
            return 50.0, "Could not compute channel correlations"

        # Get off-diagonal correlations
        mask = ~np.eye(n_channels, dtype=bool)
        correlations = np.abs(corr_matrix[mask])

        mean_corr = np.mean(correlations)

        warning = None

        if mean_corr > 0.95:
            # Too high - channels nearly identical (artifact or reference issue)
            score = max(0, (1 - mean_corr) * 500)
            warning = "Channels highly correlated - possible artifact or reference issue"
        elif mean_corr > 0.3 and mean_corr < 0.8:
            # Good moderate correlation - typical for EEG
            score = 100 - abs(mean_corr - 0.5) * 50
        elif mean_corr < 0.1:
            # Too low - channels seem independent (unusual for EEG)
            score = max(30, mean_corr * 300)
            warning = "Low channel correlation - unusual for scalp EEG"
        else:
            score = 70

        return max(0, min(100, score)), warning

    def _check_nonstationarity(self, data: np.ndarray) -> Tuple[float, Optional[str]]:
        """
        Check temporal dynamics / non-stationarity.

        Real EEG is non-stationary with variations over time.
        Synthetic or constant signals would be too stationary.
        """
        n_samples = data.shape[1]

        # Use first channel or average
        if data.shape[0] > 1:
            signal = np.mean(data, axis=0)
        else:
            signal = data[0]

        # Split into segments and compare statistics
        n_segments = min(4, n_samples // 100)
        if n_segments < 2:
            return 60.0, "Insufficient data for stationarity analysis"

        segment_size = n_samples // n_segments
        segment_vars = []
        segment_means = []

        for i in range(n_segments):
            start = i * segment_size
            end = start + segment_size
            segment = signal[start:end]
            segment_vars.append(np.var(segment))
            segment_means.append(np.mean(segment))

        # Check variance of variances (should be non-zero for EEG)
        var_coefficient = np.std(segment_vars) / (np.mean(segment_vars) + 1e-10)

        warning = None

        if var_coefficient < 0.01:
            # Too stationary - unusual for real EEG
            score = max(30, var_coefficient * 3000)
            warning = "Signal appears very stationary - may not be real EEG"
        elif var_coefficient > 2.0:
            # Highly non-stationary - could be artifact or transient
            score = max(50, 100 - var_coefficient * 10)
            warning = "High variability - may contain artifacts"
        else:
            # Good moderate non-stationarity
            score = 80 + (var_coefficient - 0.1) * 20
            score = min(100, max(60, score))

        return score, warning

    def _generate_summary(self, score: float, details: Dict[str, float],
                          is_likely_eeg: bool) -> str:
        """Generate human-readable summary."""
        if score >= 85:
            quality = "excellent"
        elif score >= 70:
            quality = "good"
        elif score >= 50:
            quality = "moderate"
        elif score >= 30:
            quality = "poor"
        else:
            quality = "very poor"

        if is_likely_eeg:
            verdict = "The data appears to be real EEG."
        else:
            verdict = "The data may not be real EEG."

        # Find weakest criteria
        weakest = min(details, key=details.get)
        weakest_score = details[weakest]

        summary = f"EEG Resemblance: {score:.1f}% ({quality})\n"
        summary += f"{verdict}\n\n"
        summary += "Criterion Scores:\n"

        for name, value in details.items():
            status = "OK" if value >= 70 else ("!" if value >= 50 else "X")
            summary += f"  [{status}] {name.replace('_', ' ').title()}: {value:.0f}%\n"

        if weakest_score < 70:
            summary += f"\nWeakest criterion: {weakest.replace('_', ' ').title()}"

        return summary


def quick_validate_eeg(data: np.ndarray, sample_rate: float = 250.0) -> Tuple[float, bool, str]:
    """
    Quick EEG validation check.

    Args:
        data: Signal data (channels x samples)
        sample_rate: Sample rate in Hz

    Returns:
        Tuple of (score, is_likely_eeg, summary)
    """
    validator = EEGValidator(sample_rate)
    result = validator.validate(data)
    return result.overall_score, result.is_likely_eeg, result.summary
