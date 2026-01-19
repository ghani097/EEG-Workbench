"""
Electrode Mapping Utility - Maps channel names to standard 10-20 positions.

Provides robust mapping from arbitrary channel names/counts to standard
electrode positions for topoplot visualization.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional


# Standard 10-20 channel names in order (19 channels)
STANDARD_10_20_NAMES = [
    'Fp1', 'Fp2', 'F7', 'F3', 'Fz', 'F4', 'F8',
    'T7', 'C3', 'Cz', 'C4', 'T8',
    'P7', 'P3', 'Pz', 'P4', 'P8',
    'O1', 'O2'
]

# Alternative names that might be used
CHANNEL_ALIASES = {
    'T3': 'T7', 'T4': 'T8', 'T5': 'P7', 'T6': 'P8',
    'FP1': 'Fp1', 'FP2': 'Fp2', 'FZ': 'Fz', 'CZ': 'Cz', 'PZ': 'Pz',
    'fp1': 'Fp1', 'fp2': 'Fp2', 'fz': 'Fz', 'cz': 'Cz', 'pz': 'Pz',
}


def get_mne_positions() -> Tuple[Dict[str, Tuple[float, float]], Dict[str, Tuple[float, float, float]]]:
    """
    Get electrode positions from MNE's standard 10-20 montage.

    Returns:
        Tuple of (2D positions dict, 3D positions dict)
    """
    pos_2d = {}
    pos_3d = {}

    try:
        import mne
        montage = mne.channels.make_standard_montage('standard_1020')
        ch_pos = montage.get_positions()['ch_pos']

        for ch, pos in ch_pos.items():
            pos_3d[ch] = (float(pos[0]), float(pos[1]), float(pos[2]))
            pos_2d[ch] = (float(pos[0]), float(pos[1]))

    except Exception as e:
        print(f"MNE montage loading failed: {e}, using fallback positions")
        # Fallback hardcoded positions (normalized to ~0.1 scale)
        pos_2d = {
            'Fp1': (-0.0294, 0.0838), 'Fp2': (0.0294, 0.0838),
            'F7': (-0.0809, 0.0405), 'F3': (-0.0490, 0.0515), 'Fz': (0.0, 0.0603),
            'F4': (0.0490, 0.0515), 'F8': (0.0809, 0.0405),
            'T7': (-0.0882, 0.0), 'C3': (-0.0588, 0.0), 'Cz': (0.0, 0.0),
            'C4': (0.0588, 0.0), 'T8': (0.0882, 0.0),
            'P7': (-0.0809, -0.0405), 'P3': (-0.0490, -0.0515), 'Pz': (0.0, -0.0603),
            'P4': (0.0490, -0.0515), 'P8': (0.0809, -0.0405),
            'O1': (-0.0294, -0.0838), 'O2': (0.0294, -0.0838),
        }
        pos_3d = {
            'Fp1': (-0.0294, 0.0838, 0.0331), 'Fp2': (0.0294, 0.0838, 0.0331),
            'F7': (-0.0809, 0.0405, 0.0), 'F3': (-0.0490, 0.0515, 0.0551),
            'Fz': (0.0, 0.0603, 0.0706), 'F4': (0.0490, 0.0515, 0.0551),
            'F8': (0.0809, 0.0405, 0.0),
            'T7': (-0.0882, 0.0, 0.0), 'C3': (-0.0588, 0.0, 0.0662),
            'Cz': (0.0, 0.0, 0.0882), 'C4': (0.0588, 0.0, 0.0662),
            'T8': (0.0882, 0.0, 0.0),
            'P7': (-0.0809, -0.0405, 0.0), 'P3': (-0.0490, -0.0515, 0.0551),
            'Pz': (0.0, -0.0603, 0.0706), 'P4': (0.0490, -0.0515, 0.0551),
            'P8': (0.0809, -0.0405, 0.0),
            'O1': (-0.0294, -0.0838, 0.0331), 'O2': (0.0294, -0.0838, 0.0331),
        }

    return pos_2d, pos_3d


# Load positions at module level
ELECTRODE_POS_2D, ELECTRODE_POS_3D = get_mne_positions()


def normalize_channel_name(name: str) -> str:
    """Normalize channel name to standard format."""
    # Check aliases
    if name in CHANNEL_ALIASES:
        return CHANNEL_ALIASES[name]
    # Check case-insensitive match
    name_upper = name.upper()
    for std_name in STANDARD_10_20_NAMES:
        if std_name.upper() == name_upper:
            return std_name
    return name


def get_channel_positions(
    channel_names: List[str],
    n_channels: Optional[int] = None
) -> Tuple[List[str], Dict[str, Tuple[float, float]], Dict[str, Tuple[float, float, float]]]:
    """
    Get electrode positions for given channels.

    If channel names don't match standard names, assigns standard 10-20 names
    to the first N channels based on count.

    Args:
        channel_names: List of channel names from stream
        n_channels: Optional override for number of channels

    Returns:
        Tuple of (matched_names, pos_2d_dict, pos_3d_dict)
    """
    if n_channels is None:
        n_channels = len(channel_names)

    # Try to match channel names to standard positions
    matched_2d = {}
    matched_3d = {}
    matched_names = []

    for i, name in enumerate(channel_names[:n_channels]):
        norm_name = normalize_channel_name(name)

        if norm_name in ELECTRODE_POS_2D:
            matched_2d[norm_name] = ELECTRODE_POS_2D[norm_name]
            matched_3d[norm_name] = ELECTRODE_POS_3D[norm_name]
            matched_names.append(norm_name)

    # If we didn't match enough channels, use standard names for available positions
    if len(matched_names) < 3:
        # Fall back to assigning standard 10-20 names to channels by index
        n_std = min(n_channels, len(STANDARD_10_20_NAMES))
        matched_names = STANDARD_10_20_NAMES[:n_std]
        matched_2d = {name: ELECTRODE_POS_2D[name] for name in matched_names}
        matched_3d = {name: ELECTRODE_POS_3D[name] for name in matched_names}

    return matched_names, matched_2d, matched_3d


class ElectrodeMapper:
    """
    Maps streaming data channels to electrode positions.

    Handles channel name matching and provides consistent mapping
    for topoplot visualization.
    """

    def __init__(self):
        self._channel_names: List[str] = []
        self._matched_names: List[str] = []
        self._pos_2d: Dict[str, Tuple[float, float]] = {}
        self._pos_3d: Dict[str, Tuple[float, float, float]] = {}
        self._channel_to_idx: Dict[str, int] = {}

    def set_channels(self, channel_names: List[str]) -> None:
        """
        Set channel names and compute position mapping.

        Args:
            channel_names: List of channel names from stream
        """
        self._channel_names = channel_names
        n_channels = len(channel_names)

        # Try to match each channel name
        self._matched_names = []
        self._pos_2d = {}
        self._pos_3d = {}
        self._channel_to_idx = {}

        for i, name in enumerate(channel_names):
            norm_name = normalize_channel_name(name)

            if norm_name in ELECTRODE_POS_2D:
                self._matched_names.append(norm_name)
                self._pos_2d[norm_name] = ELECTRODE_POS_2D[norm_name]
                self._pos_3d[norm_name] = ELECTRODE_POS_3D[norm_name]
                self._channel_to_idx[norm_name] = i

        # If not enough matched, assign standard names by position
        if len(self._matched_names) < 3 and n_channels > 0:
            n_std = min(n_channels, len(STANDARD_10_20_NAMES))
            self._matched_names = STANDARD_10_20_NAMES[:n_std]
            self._pos_2d = {name: ELECTRODE_POS_2D[name] for name in self._matched_names}
            self._pos_3d = {name: ELECTRODE_POS_3D[name] for name in self._matched_names}
            self._channel_to_idx = {name: i for i, name in enumerate(self._matched_names)}

        print(f"ElectrodeMapper: {len(self._matched_names)} channels mapped: {self._matched_names[:5]}...")

    @property
    def matched_channels(self) -> List[str]:
        """Get list of matched channel names."""
        return self._matched_names

    @property
    def positions_2d(self) -> Dict[str, Tuple[float, float]]:
        """Get 2D electrode positions."""
        return self._pos_2d

    @property
    def positions_3d(self) -> Dict[str, Tuple[float, float, float]]:
        """Get 3D electrode positions."""
        return self._pos_3d

    def get_values_for_electrodes(self, data: np.ndarray) -> Tuple[List[str], np.ndarray]:
        """
        Extract values for matched electrodes from data array.

        Args:
            data: Per-channel values array (n_channels,)

        Returns:
            Tuple of (channel_names, values_array)
        """
        if len(self._matched_names) == 0:
            return [], np.array([])

        values = []
        names = []

        for name in self._matched_names:
            idx = self._channel_to_idx.get(name)
            if idx is not None and idx < len(data):
                values.append(data[idx])
                names.append(name)

        return names, np.array(values)


# Global mapper instance
_electrode_mapper = ElectrodeMapper()


def get_electrode_mapper() -> ElectrodeMapper:
    """Get the global electrode mapper instance."""
    return _electrode_mapper
