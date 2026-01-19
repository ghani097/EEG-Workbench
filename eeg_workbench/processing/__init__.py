# Processing module - Signal processing and analysis
from .filters import bandpass_filter, design_fir_bandpass, RealTimeFilter
from .fft_analysis import compute_psd, compute_band_powers
from .metrics import CognitiveMetrics
from .connectivity import compute_coherence_matrix
from .electrode_mapping import ElectrodeMapper, get_electrode_mapper
from .eeg_validator import EEGValidator, ValidationResult, quick_validate_eeg
