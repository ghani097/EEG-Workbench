# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-01-19

### Added
- Initial release of EEG Workbench
- Real-time LSL (Lab Streaming Layer) stream connection
- Auto-discovery of available LSL streams
- Multi-channel signal visualization panel
- 3D brain visualization with MNE fsaverage mesh
  - Interpolated cortical activity display
  - Configurable smoothing buffer (1-50 frames)
  - Multiple colormap options
  - Auto-rotate and interactive controls
- 2D topographic scalp map
- Real-time spectrogram display
- Connectivity matrix (coherence) visualization
- Dashboard with mental workload metrics
  - Engagement index
  - Focus index
  - Relaxation index
  - Band power bar chart
- ASR (Artifact Subspace Reconstruction) integration
  - Calibration dialog
  - Real-time artifact removal
- EEG Data Validation system
  - Automatic validation on connection
  - 5 validation criteria:
    - Amplitude range check
    - Frequency content analysis
    - Spectral slope (1/f) verification
    - Channel correlation assessment
    - Temporal dynamics evaluation
  - Visual score display with detailed breakdown
- Bandpass filtering (1-50 Hz)
- FFT-based frequency analysis
- Dark theme UI (QDarkStyle)
- Flexible dockable panel layout (PyQtAds)
- Layout save/load functionality
- Status bar with real-time metrics

### Technical Features
- Thread-safe circular buffer for signal data
- Background LSL reading thread
- Qt signal-based architecture
- Modular processing pipeline
- Graceful fallback for optional dependencies
