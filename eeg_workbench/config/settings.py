"""
Application settings and configuration.
"""

from dataclasses import dataclass, field
from typing import Dict, Tuple, List
from pathlib import Path
import json


@dataclass
class ASRSettings:
    """ASR (Artifact Subspace Reconstruction) settings."""
    enabled: bool = True
    cutoff: float = 20.0
    window_seconds: float = 15.0
    calibration_seconds: float = 15.0


@dataclass
class FilterSettings:
    """Signal filtering settings."""
    enabled: bool = True
    low_freq: float = 1.0
    high_freq: float = 40.0
    notch_freq: float = 50.0
    notch_enabled: bool = False


@dataclass
class DisplaySettings:
    """Display and visualization settings."""
    update_rate_hz: float = 20.0
    window_seconds: float = 10.0
    auto_scale: bool = True
    scale_factor: float = 1.0
    collapsed_view: bool = False
    hide_flat_channels: bool = False


@dataclass
class TopoplotSettings:
    """Topoplot visualization settings."""
    mode: str = "latest"  # "latest", "window_mean", "window_rms"
    colormap: str = "jet"
    show_3d: bool = True
    auto_rotate: bool = False
    rotation_speed: float = 1.0


# Frequency band definitions (Hz)
FREQ_BANDS: Dict[str, Tuple[float, float]] = {
    'Delta': (0.5, 4),
    'Theta': (4, 8),
    'Alpha': (8, 13),
    'Beta': (13, 30),
    'Gamma': (30, 50)
}

# Brain region definitions (channel groups for 10-20 system)
BRAIN_REGIONS: Dict[str, List[str]] = {
    'Frontal': ['Fp1', 'Fp2', 'F7', 'F3', 'Fz', 'F4', 'F8'],
    'Central': ['T7', 'C3', 'Cz', 'C4', 'T8'],
    'Parietal': ['P7', 'P3', 'Pz', 'P4', 'P8', 'O1', 'O2']
}

# Standard 10-20 EEG channel names
EEG_CHANNELS_10_20 = [
    'Fp1', 'Fp2', 'F7', 'F3', 'Fz', 'F4', 'F8',
    'T7', 'C3', 'Cz', 'C4', 'T8',
    'P7', 'P3', 'Pz', 'P4', 'P8', 'O1', 'O2'
]

# Standard 10-20 electrode positions (3D coordinates normalized)
ELECTRODE_POSITIONS_3D = {
    'Fp1': (-0.03, -0.08, 0.05),
    'Fp2': (0.03, -0.08, 0.05),
    'F7': (-0.08, -0.04, 0.02),
    'F3': (-0.05, -0.05, 0.06),
    'Fz': (0.0, -0.06, 0.08),
    'F4': (0.05, -0.05, 0.06),
    'F8': (0.08, -0.04, 0.02),
    'T7': (-0.09, 0.0, 0.0),
    'C3': (-0.06, 0.0, 0.07),
    'Cz': (0.0, 0.0, 0.09),
    'C4': (0.06, 0.0, 0.07),
    'T8': (0.09, 0.0, 0.0),
    'P7': (-0.07, 0.05, 0.0),
    'P3': (-0.04, 0.05, 0.06),
    'Pz': (0.0, 0.06, 0.07),
    'P4': (0.04, 0.05, 0.06),
    'P8': (0.07, 0.05, 0.0),
    'O1': (-0.02, 0.08, 0.02),
    'O2': (0.02, 0.08, 0.02),
}


@dataclass
class AppSettings:
    """Main application settings."""
    asr: ASRSettings = field(default_factory=ASRSettings)
    filter: FilterSettings = field(default_factory=FilterSettings)
    display: DisplaySettings = field(default_factory=DisplaySettings)
    topoplot: TopoplotSettings = field(default_factory=TopoplotSettings)

    # Convenience properties for flat access
    @property
    def buffer_duration(self) -> float:
        """Buffer duration in seconds."""
        return 60.0  # 60 second buffer for ASR windowing

    @property
    def asr_calibration_duration(self) -> float:
        """ASR calibration duration in seconds."""
        return self.asr.calibration_seconds

    def save(self, filepath: Path) -> None:
        """Save settings to JSON file."""
        data = {
            'asr': self.asr.__dict__,
            'filter': self.filter.__dict__,
            'display': self.display.__dict__,
            'topoplot': self.topoplot.__dict__,
        }
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, filepath: Path) -> 'AppSettings':
        """Load settings from JSON file."""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            return cls(
                asr=ASRSettings(**data.get('asr', {})),
                filter=FilterSettings(**data.get('filter', {})),
                display=DisplaySettings(**data.get('display', {})),
                topoplot=TopoplotSettings(**data.get('topoplot', {})),
            )
        except Exception:
            return cls()


# Global settings instance
settings = AppSettings()

# Alias for backward compatibility
Settings = AppSettings
STANDARD_10_20_CHANNELS = EEG_CHANNELS_10_20
