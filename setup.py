"""
EEG Workbench - Real-time EEG visualization and analysis workbench.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

setup(
    name="eeg-workbench",
    version="1.0.0",
    author="EEG Workbench Contributors",
    author_email="",
    description="Real-time EEG visualization and analysis workbench with LSL support",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/YOUR_USERNAME/EEG-Workbench",
    project_urls={
        "Bug Tracker": "https://github.com/YOUR_USERNAME/EEG-Workbench/issues",
        "Documentation": "https://github.com/YOUR_USERNAME/EEG-Workbench#readme",
        "Source Code": "https://github.com/YOUR_USERNAME/EEG-Workbench",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: X11 Applications :: Qt",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Healthcare Industry",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Medical Science Apps.",
        "Topic :: Scientific/Engineering :: Visualization",
    ],
    python_requires=">=3.8",
    install_requires=[
        "PyQt5>=5.15.0",
        "pyqtgraph>=0.13.0",
        "numpy>=1.21.0",
        "scipy>=1.7.0",
        "pylsl>=1.16.0",
    ],
    extras_require={
        "full": [
            "QDarkStyle>=3.0.0",
            "PyQtAds>=3.8.0",
            "mne>=1.0.0",
            "pyvista>=0.38.0",
            "pyvistaqt>=0.9.0",
            "asrpy>=0.0.3",
            "vtk>=9.0.0",
        ],
        "3d": [
            "mne>=1.0.0",
            "pyvista>=0.38.0",
            "pyvistaqt>=0.9.0",
            "vtk>=9.0.0",
        ],
        "dev": [
            "pytest>=7.0.0",
            "pytest-qt>=4.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.900",
        ],
    },
    entry_points={
        "console_scripts": [
            "eeg-workbench=eeg_workbench.main:main",
        ],
        "gui_scripts": [
            "eeg-workbench-gui=eeg_workbench.main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "eeg_workbench": [
            "resources/*",
        ],
    },
    keywords=[
        "eeg",
        "electroencephalography",
        "neuroscience",
        "brain",
        "bci",
        "brain-computer-interface",
        "lsl",
        "lab-streaming-layer",
        "real-time",
        "visualization",
        "signal-processing",
    ],
)
