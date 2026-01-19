"""
3D Brain Visualization - Realistic cortex with distributed activity.

Uses MNE's fsaverage brain mesh for realistic visualization.
Shows interpolated EEG activity across a real brain surface.
"""

import numpy as np
from typing import Dict, List, Optional
from scipy.interpolate import Rbf
import os

try:
    from PyQt5 import QtWidgets, QtCore
except ImportError:
    try:
        from PyQt6 import QtWidgets, QtCore
    except ImportError:
        from PySide6 import QtWidgets, QtCore

from ...processing.electrode_mapping import (
    ElectrodeMapper, ELECTRODE_POS_3D, STANDARD_10_20_NAMES
)

# Check for pyvista availability
_PYVISTA_AVAILABLE = False
try:
    import pyvista as pv
    from pyvistaqt import QtInteractor
    _PYVISTA_AVAILABLE = True
except ImportError:
    pass


def get_mne_brain_mesh():
    """
    Get brain mesh from MNE's fsaverage subject.

    Returns:
        pyvista mesh or None if not available
    """
    try:
        import mne

        # Download fsaverage if needed
        fs_dir = mne.datasets.fetch_fsaverage(verbose=False)
        subjects_dir = os.path.dirname(fs_dir)

        # Load the brain surface
        lh_surf = os.path.join(fs_dir, 'surf', 'lh.pial')
        rh_surf = os.path.join(fs_dir, 'surf', 'rh.pial')

        if os.path.exists(lh_surf) and os.path.exists(rh_surf):
            # Read surfaces using MNE
            lh_coords, lh_faces = mne.read_surface(lh_surf)
            rh_coords, rh_faces = mne.read_surface(rh_surf)

            # Scale to meters (MNE uses mm)
            lh_coords = lh_coords / 1000.0
            rh_coords = rh_coords / 1000.0

            # Create PyVista meshes
            lh_mesh = pv.PolyData(lh_coords, np.hstack([
                np.full((len(lh_faces), 1), 3, dtype=np.int64),
                lh_faces
            ]))
            rh_mesh = pv.PolyData(rh_coords, np.hstack([
                np.full((len(rh_faces), 1), 3, dtype=np.int64),
                rh_faces
            ]))

            # Combine hemispheres
            brain_mesh = lh_mesh + rh_mesh

            # Center the mesh
            center = brain_mesh.center
            brain_mesh.points -= center

            # Scale to standard size
            bounds = brain_mesh.bounds
            max_dim = max(bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4])
            scale_factor = 0.18 / max_dim
            brain_mesh.points *= scale_factor

            print("Loaded MNE fsaverage brain mesh")
            return brain_mesh

    except Exception as e:
        print(f"Could not load MNE brain mesh: {e}")

    return None


def create_realistic_brain_mesh():
    """
    Create a realistic brain mesh procedurally if MNE mesh unavailable.

    Creates a brain with two hemispheres, gyri, and sulci.
    """
    if not _PYVISTA_AVAILABLE:
        return None

    # Create two hemispheres
    def create_hemisphere(side='left'):
        # Base hemisphere
        hemisphere = pv.Sphere(
            radius=0.075,
            center=(0.04 if side == 'right' else -0.04, 0, 0.01),
            theta_resolution=60,
            phi_resolution=60
        )

        points = hemisphere.points.copy()
        x, y, z = points[:, 0], points[:, 1], points[:, 2]

        # Shape the hemisphere
        # Flatten the medial side (where hemispheres meet)
        if side == 'left':
            medial_factor = np.clip(1.0 - np.exp(-((x + 0.04)**2) / 0.0008), 0.3, 1.0)
        else:
            medial_factor = np.clip(1.0 - np.exp(-((x - 0.04)**2) / 0.0008), 0.3, 1.0)
        points[:, 0] *= medial_factor

        # Elongate front-back
        points[:, 1] *= 1.15

        # Flatten bottom
        bottom_mask = z < 0
        points[bottom_mask, 2] *= 0.7

        # Add frontal lobe bulge
        frontal_bulge = 0.012 * np.exp(-((y - 0.05)**2) / 0.002) * np.exp(-(z**2) / 0.003)
        points[:, 1] += frontal_bulge

        # Add occipital lobe
        occipital = 0.008 * np.exp(-((y + 0.07)**2) / 0.001)
        points[:, 1] -= occipital

        # Add temporal lobe bulge
        temporal_bulge = 0.015 * np.exp(-((z + 0.02)**2) / 0.001) * np.exp(-((y + 0.01)**2) / 0.003)
        if side == 'left':
            temporal_bulge *= np.exp(-((x + 0.06)**2) / 0.001)
        else:
            temporal_bulge *= np.exp(-((x - 0.06)**2) / 0.001)
        points[:, 0] += temporal_bulge * (1 if side == 'right' else -1)

        # Add gyri and sulci
        np.random.seed(42 if side == 'left' else 43)

        # Major sulci patterns
        # Central sulcus
        central_depth = 0.004 * np.sin(12 * y) * np.exp(-((z - 0.03)**2) / 0.002)
        points[:, 2] -= central_depth * np.where(z > 0, 1, 0.2)

        # Lateral sulcus
        lateral_depth = 0.005 * np.exp(-((z + 0.01)**2) / 0.0008) * np.exp(-((y + 0.01)**2) / 0.003)
        points[:, 2] -= lateral_depth

        # Precentral and postcentral gyri
        gyri_pattern = 0.003 * np.sin(15 * y + 5 * x) * np.cos(10 * z) * np.where(z > -0.02, 1, 0.3)
        points[:, 2] += gyri_pattern

        # Fine gyri texture
        fine_texture = 0.002 * np.sin(25 * x + 20 * y) * np.cos(22 * z + 18 * y)
        fine_texture *= np.where(z > -0.03, 1, 0.2)
        points[:, 2] += fine_texture

        # Superior temporal gyrus
        stg = 0.003 * np.exp(-((z + 0.015)**2) / 0.0005) * np.exp(-((y)**2) / 0.002)
        points[:, 2] -= stg * 0.5

        hemisphere.points = points
        return hemisphere

    # Create both hemispheres
    left_hemi = create_hemisphere('left')
    right_hemi = create_hemisphere('right')

    # Combine
    brain = left_hemi + right_hemi

    # Smooth slightly
    brain = brain.smooth(n_iter=20, relaxation_factor=0.1)

    return brain


class Topoplot3D(QtWidgets.QWidget):
    """
    3D brain visualization with interpolated cortical activity.

    Features:
    - Realistic brain mesh (MNE fsaverage or procedural)
    - Interpolated activity across brain surface
    - Electrode position markers
    - Auto-rotate animation
    - Interactive rotation
    - Multiple colormaps
    - Smoothing buffer for stable updates
    """

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)

        # Electrode mapping
        self._mapper = ElectrodeMapper()
        self._channel_names: List[str] = []

        self._auto_rotate = False
        self._rotation_angle = 0.0
        self._colormap = 'RdBu_r'
        self._show_electrodes = True
        self._opacity = 0.95

        # Smoothing buffer for stable visualization
        self._buffer_size = 10  # Number of frames to average (higher = smoother)
        self._value_buffer: List[np.ndarray] = []
        self._update_counter = 0
        self._update_interval = 3  # Update mesh every N frames (reduces flicker)

        if _PYVISTA_AVAILABLE:
            self._setup_ui_pyvista()
        else:
            self._setup_ui_fallback()

        # Rotation timer
        self._rotation_timer = QtCore.QTimer(self)
        self._rotation_timer.timeout.connect(self._update_rotation)

    def _setup_ui_pyvista(self) -> None:
        """Set up UI with PyVista 3D rendering."""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Create PyVista Qt interactor
        self.plotter = QtInteractor(self)
        layout.addWidget(self.plotter.interactor)

        # Control panel
        controls = QtWidgets.QHBoxLayout()

        self.rotate_check = QtWidgets.QCheckBox("Auto-rotate")
        self.rotate_check.toggled.connect(self.enable_auto_rotate)
        controls.addWidget(self.rotate_check)

        self.electrodes_check = QtWidgets.QCheckBox("Electrodes")
        self.electrodes_check.setChecked(True)
        self.electrodes_check.toggled.connect(self._toggle_electrodes)
        controls.addWidget(self.electrodes_check)

        self.colormap_combo = QtWidgets.QComboBox()
        self.colormap_combo.addItems(['RdBu_r', 'jet', 'viridis', 'plasma', 'coolwarm', 'hot'])
        self.colormap_combo.currentTextChanged.connect(self.set_colormap)
        controls.addWidget(QtWidgets.QLabel("Colormap:"))
        controls.addWidget(self.colormap_combo)

        # Smoothing buffer size control
        controls.addWidget(QtWidgets.QLabel("Smoothing:"))
        self.smooth_spin = QtWidgets.QSpinBox()
        self.smooth_spin.setRange(1, 50)
        self.smooth_spin.setValue(self._buffer_size)
        self.smooth_spin.setToolTip("Number of frames to average (higher = smoother but slower response)")
        self.smooth_spin.valueChanged.connect(self.set_buffer_size)
        controls.addWidget(self.smooth_spin)

        controls.addStretch()
        layout.addLayout(controls)

        self._using_pyvista = True
        self._brain_initialized = False
        self._electrodes_initialized = False

    def _setup_ui_fallback(self) -> None:
        """Set up fallback UI when PyVista is not available."""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        label = QtWidgets.QLabel(
            "3D visualization requires PyVista.\n"
            "Install with: pip install pyvista pyvistaqt"
        )
        label.setAlignment(QtCore.Qt.AlignCenter)
        label.setStyleSheet("color: #888888; font-size: 12pt;")
        layout.addWidget(label)

        self._using_pyvista = False

    def _setup_brain_model(self) -> None:
        """Create the brain cortex mesh."""
        if not _PYVISTA_AVAILABLE or self._brain_initialized:
            return

        # Try to get MNE brain mesh first
        self.brain_mesh = get_mne_brain_mesh()

        # Fall back to procedural mesh
        if self.brain_mesh is None:
            print("Using procedural brain mesh")
            self.brain_mesh = create_realistic_brain_mesh()

        if self.brain_mesh is None:
            print("Could not create brain mesh")
            return

        # Compute normals for better lighting
        self.brain_mesh.compute_normals(inplace=True)

        # Initialize scalars for coloring
        self._activity_data = np.full(self.brain_mesh.n_points, 0.5)
        self.brain_mesh['activity'] = self._activity_data

        # Add brain to plotter and store actor reference
        self._brain_actor = self.plotter.add_mesh(
            self.brain_mesh,
            scalars='activity',
            cmap=self._colormap,
            clim=[0, 1],
            smooth_shading=True,
            opacity=self._opacity,
            show_scalar_bar=True,
            scalar_bar_args={
                'title': 'Activity',
                'position_x': 0.85,
                'width': 0.08,
                'title_font_size': 10,
                'label_font_size': 8
            },
            name='brain'
        )

        # Set camera for top-down view (like the reference image)
        self.plotter.camera_position = 'xz'
        self.plotter.camera.elevation = 80
        self.plotter.camera.azimuth = 180
        self.plotter.camera.zoom(1.5)

        # Set background
        self.plotter.set_background('white')

        self._brain_initialized = True
        print(f"Brain mesh initialized: {self.brain_mesh.n_points} vertices")

    def _setup_electrodes(self) -> None:
        """Initialize electrode position markers."""
        if not _PYVISTA_AVAILABLE:
            return

        matched = self._mapper.matched_channels
        if len(matched) == 0:
            return

        # Get 3D positions for matched channels
        positions = []
        labels = []
        for ch in matched:
            if ch in self._mapper.positions_3d:
                pos = self._mapper.positions_3d[ch]
                # Scale to match brain mesh size
                positions.append([pos[0] * 1.0, pos[1] * 1.0, pos[2] * 1.0 + 0.01])
                labels.append(ch)

        if len(positions) == 0:
            return

        self._electrode_positions = np.array(positions)
        self._electrode_labels = labels

        # Create electrode point cloud
        self.electrode_points = pv.PolyData(self._electrode_positions)
        self.electrode_points['labels'] = labels

        self._add_electrode_markers()
        self._electrodes_initialized = True

    def _add_electrode_markers(self) -> None:
        """Add electrode markers to the visualization."""
        if not hasattr(self, 'electrode_points') or not self._show_electrodes:
            return

        # Remove existing
        try:
            self.plotter.remove_actor('electrodes')
            self.plotter.remove_actor('electrode_labels')
        except:
            pass

        if not self._show_electrodes:
            return

        # Add electrode spheres
        self.plotter.add_mesh(
            self.electrode_points.glyph(
                geom=pv.Sphere(radius=0.005),
                scale=False
            ),
            color='red',
            name='electrodes'
        )

        # Add labels
        self.plotter.add_point_labels(
            self.electrode_points,
            'labels',
            font_size=10,
            point_color='red',
            point_size=1,
            render_points_as_spheres=True,
            always_visible=True,
            shape_opacity=0.0,
            text_color='black',
            name='electrode_labels'
        )

    def _toggle_electrodes(self, show: bool) -> None:
        """Toggle electrode marker visibility."""
        self._show_electrodes = show
        if self._electrodes_initialized:
            if show:
                self._add_electrode_markers()
            else:
                try:
                    self.plotter.remove_actor('electrodes')
                    self.plotter.remove_actor('electrode_labels')
                except:
                    pass
            try:
                self.plotter.render()
            except:
                pass

    def _interpolate_activity(self, values: np.ndarray) -> np.ndarray:
        """
        Interpolate electrode values across brain surface using RBF.
        """
        if not hasattr(self, '_electrode_positions') or len(values) == 0:
            return np.full(self.brain_mesh.n_points, 0.5)

        positions = self._electrode_positions
        n_electrodes = min(len(values), len(positions))

        if n_electrodes < 3:
            return np.full(self.brain_mesh.n_points, 0.5)

        elec_pos = positions[:n_electrodes]
        elec_vals = values[:n_electrodes]

        # Normalize values to 0-1
        v_min, v_max = elec_vals.min(), elec_vals.max()
        if v_max > v_min:
            elec_vals_norm = (elec_vals - v_min) / (v_max - v_min)
        else:
            elec_vals_norm = np.full_like(elec_vals, 0.5)

        try:
            # Create RBF interpolator
            rbf = Rbf(
                elec_pos[:, 0], elec_pos[:, 1], elec_pos[:, 2],
                elec_vals_norm,
                function='thin_plate',
                smooth=0.1
            )

            # Interpolate to brain mesh vertices
            brain_pts = self.brain_mesh.points
            activity = rbf(brain_pts[:, 0], brain_pts[:, 1], brain_pts[:, 2])

            # Clip to valid range
            activity = np.clip(activity, 0, 1)

            return activity

        except Exception as e:
            print(f"RBF interpolation error: {e}")
            return np.full(self.brain_mesh.n_points, 0.5)

    def set_channel_names(self, names: List[str]) -> None:
        """Set channel names and configure electrode mapping."""
        self._channel_names = names
        self._mapper.set_channels(names)

        if _PYVISTA_AVAILABLE:
            self._setup_brain_model()
            self._setup_electrodes()

        print(f"Topoplot3D: Set {len(names)} channels, mapped {len(self._mapper.matched_channels)}")

    def update_values(self, values) -> None:
        """Update brain surface coloring based on activity values."""
        if not _PYVISTA_AVAILABLE or not self._brain_initialized:
            return

        if hasattr(values, 'numpy'):
            values = values.numpy()
        values = np.asarray(values).flatten()

        if len(values) == 0:
            return

        channels, vals = self._mapper.get_values_for_electrodes(values)

        if len(vals) < 3:
            return

        # Add to smoothing buffer
        self._value_buffer.append(vals.copy())

        # Trim buffer to size
        while len(self._value_buffer) > self._buffer_size:
            self._value_buffer.pop(0)

        # Check if we should update this frame
        self._update_counter += 1
        if self._update_counter < self._update_interval:
            return
        self._update_counter = 0

        # Average values across buffer for smooth display
        if len(self._value_buffer) > 0:
            smoothed_vals = np.mean(self._value_buffer, axis=0)
        else:
            smoothed_vals = vals

        # Interpolate activity across brain surface
        activity = self._interpolate_activity(smoothed_vals)

        # Update scalars in place (no remove/add to avoid flickering)
        try:
            # Update the mesh's point data directly
            self.brain_mesh.point_data['activity'][:] = activity

            # Signal VTK that the data has been modified
            self.brain_mesh.Modified()

            # If we have an actor reference, update its mapper
            if hasattr(self, '_brain_actor') and self._brain_actor is not None:
                mapper = self._brain_actor.GetMapper()
                if mapper is not None:
                    mapper.Update()

            # Render the updated view
            self.plotter.render()
        except Exception as e:
            print(f"Error updating brain mesh: {e}")

    def set_buffer_size(self, size: int) -> None:
        """Set the smoothing buffer size."""
        self._buffer_size = max(1, min(30, size))
        # Trim buffer if needed
        while len(self._value_buffer) > self._buffer_size:
            self._value_buffer.pop(0)

    def set_update_interval(self, interval: int) -> None:
        """Set how often the mesh updates (every N frames)."""
        self._update_interval = max(1, interval)

    def get_buffer_size(self) -> int:
        """Get current buffer size."""
        return self._buffer_size

    def enable_auto_rotate(self, enabled: bool) -> None:
        """Enable/disable automatic brain rotation."""
        self._auto_rotate = enabled
        if enabled:
            self._rotation_timer.start(50)
        else:
            self._rotation_timer.stop()

    def _update_rotation(self) -> None:
        """Animate brain rotation."""
        if not _PYVISTA_AVAILABLE:
            return

        self._rotation_angle += 0.8
        if self._rotation_angle >= 360:
            self._rotation_angle = 0

        try:
            self.plotter.camera.azimuth = 180 + self._rotation_angle
            self.plotter.render()
        except:
            pass

    def set_colormap(self, name: str) -> None:
        """Change colormap for brain activity coloring."""
        self._colormap = name
        if self._brain_initialized:
            try:
                # For colormap changes, we need to remove and re-add the mesh
                # But do it cleanly with proper cleanup
                self.plotter.remove_actor('brain')

                # Re-add with new colormap
                self._brain_actor = self.plotter.add_mesh(
                    self.brain_mesh,
                    scalars='activity',
                    cmap=self._colormap,
                    clim=[0, 1],
                    smooth_shading=True,
                    opacity=self._opacity,
                    show_scalar_bar=True,
                    scalar_bar_args={
                        'title': 'Activity',
                        'position_x': 0.85,
                        'width': 0.08
                    },
                    name='brain'
                )
                self.plotter.render()
            except Exception as e:
                print(f"Error changing colormap: {e}")

    # Compatibility methods
    def set_data(self, values: Dict[str, float]) -> None:
        """Compatibility method for dict input."""
        if not values:
            return
        channels = list(values.keys())
        vals = np.array([values[ch] for ch in channels])
        self.set_channel_names(channels)
        self.update_values(vals)

    def set_data_array(self, data: np.ndarray, channels: List[str]) -> None:
        """Compatibility method."""
        self.set_channel_names(channels)
        self.update_values(data)
