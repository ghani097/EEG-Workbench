# EEG Workbench

A real-time EEG visualization and analysis workbench with LSL (Lab Streaming Layer) support, artifact removal, and advanced 3D brain visualization.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## Features

### Real-Time Data Streaming
- **LSL Integration**: Connect to any Lab Streaming Layer compatible EEG device
- **Auto Stream Discovery**: Automatically discovers available LSL streams on your network
- **Configurable Buffer**: Adjustable data buffer for different latency requirements

### Signal Processing
- **Real-Time Filtering**: Bandpass filter (1-50 Hz default) for clean signal display
- **ASR Artifact Removal**: Artifact Subspace Reconstruction for automatic artifact rejection
- **FFT Analysis**: Real-time frequency domain analysis with band power computation

### EEG Data Validation
- **Automatic Validation**: Checks incoming data to verify it resembles real EEG
- **5 Validation Criteria**:
  - Amplitude Range (typical EEG: -200 to +200 µV)
  - Frequency Content (power in physiological bands)
  - Spectral Slope (1/f pink noise characteristic)
  - Channel Correlation (spatial patterns)
  - Temporal Dynamics (non-stationarity)
- **Resemblance Score**: 0-100% score indicating how closely data matches real EEG

### Visualizations

| Panel | Description |
|-------|-------------|
| **Signal Panel** | Multi-channel EEG trace display with channel visibility toggles |
| **3D Brain** | Realistic brain mesh with interpolated cortical activity (MNE fsaverage) |
| **2D Topoplot** | Traditional scalp topography map |
| **Spectrogram** | Time-frequency representation per channel |
| **Connectivity** | Real-time coherence matrix between channels |
| **Dashboard** | Mental workload metrics (engagement, focus, relaxation) with gauges |

### 3D Brain Visualization
- **Realistic Brain Mesh**: Uses MNE's fsaverage brain or procedural fallback
- **Smooth Updates**: Buffered updates with configurable smoothing
- **Interactive**: Rotate, zoom, and pan the 3D view
- **Auto-Rotate**: Optional automatic rotation animation
- **Multiple Colormaps**: RdBu_r, jet, viridis, plasma, coolwarm, hot

### User Interface
- **Dark Theme**: Modern dark theme with QDarkStyle
- **Dockable Panels**: Flexible layout with draggable panels (PyQtAds)
- **Layout Persistence**: Save and load custom panel arrangements
- **Status Bar**: Real-time FPS, sample rate, connection status, and EEG validation score

## Screenshots

*Coming soon*

## Installation

### Prerequisites
- Python 3.8 or higher
- Git

### Quick Install

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/EEG-Workbench.git
cd EEG-Workbench

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python -m eeg_workbench.main
```

### Dependencies

**Core (Required)**
- PyQt5 >= 5.15.0
- pyqtgraph >= 0.13.0
- numpy >= 1.21.0
- scipy >= 1.7.0
- pylsl >= 1.16.0

**Optional (Enhanced Features)**
- QDarkStyle >= 3.0.0 (dark theme)
- PyQtAds >= 3.8.0 (advanced docking)
- mne >= 1.0.0 (realistic brain mesh)
- pyvista >= 0.38.0 (3D visualization)
- pyvistaqt >= 0.9.0 (PyVista Qt integration)
- asrpy >= 0.0.3 (ASR artifact removal)

## Usage

### Starting the Application

```bash
python -m eeg_workbench.main
```

### Connecting to an LSL Stream

1. Click **Refresh** to discover available LSL streams
2. Select a stream from the dropdown
3. Click **Connect**
4. (Optional) EEG validation dialog will appear - review and proceed

### ASR Calibration

1. Connect to a stream first
2. Click **Calibrate** in the toolbar
3. Follow on-screen instructions (sit still, eyes open, relax)
4. Wait for calibration to complete (~15 seconds)
5. Click **Toggle** to enable/disable ASR

### Manual EEG Validation

1. Connect to a stream
2. Click **Validate EEG** in the toolbar
3. Review the validation results and criteria scores

### Adjusting 3D Visualization Smoothing

In the 3D Head panel:
- **Smoothing** spinbox: Higher values = smoother but slower response (default: 10)
- Values 1-50 available

## Project Structure

```
EEG-Workbench/
├── eeg_workbench/
│   ├── __init__.py
│   ├── main.py                 # Application entry point
│   ├── config/
│   │   ├── settings.py         # Configuration and constants
│   │   └── themes.py           # UI theme definitions
│   ├── core/
│   │   ├── lsl_reader.py       # LSL stream reading
│   │   ├── signal_buffer.py    # Circular buffer implementation
│   │   └── stream_discovery.py # LSL stream discovery
│   ├── processing/
│   │   ├── filters.py          # Bandpass filtering
│   │   ├── fft_analysis.py     # Frequency analysis
│   │   ├── metrics.py          # Cognitive metrics
│   │   ├── connectivity.py     # Coherence computation
│   │   ├── electrode_mapping.py# 10-20 electrode mapping
│   │   ├── eeg_validator.py    # EEG data validation
│   │   └── asr/                # ASR artifact removal
│   ├── ui/
│   │   ├── main_window.py      # Main application window
│   │   ├── toolbar.py          # Main toolbar
│   │   ├── dock_manager.py     # Docking system
│   │   └── dialogs/            # Dialog windows
│   └── visualization/
│       ├── panels/             # Large visualization panels
│       └── widgets/            # Reusable visualization widgets
├── requirements.txt
├── setup.py
├── LICENSE
└── README.md
```

## Supported EEG Systems

Any EEG system that supports LSL streaming, including:
- OpenBCI (Cyton, Ganglion)
- Emotiv (EPOC, Insight)
- Muse
- BrainProducts
- g.tec
- ANT Neuro
- And many more...

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [MNE-Python](https://mne.tools/) for the fsaverage brain mesh
- [PyVista](https://docs.pyvista.org/) for 3D visualization
- [Lab Streaming Layer](https://github.com/sccn/labstreaminglayer) for real-time data streaming
- [ASRpy](https://github.com/DiGyt/asrpy) for artifact removal

## Version History

- **v1.0.0** (2026-01-19)
  - Initial release
  - Real-time LSL streaming
  - 3D brain visualization with smoothing
  - EEG data validation system
  - ASR artifact removal
  - Multiple visualization panels
  - Dark theme UI

## Contact

For questions or support, please open an issue on GitHub.
