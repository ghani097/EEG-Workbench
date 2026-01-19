"""
Color themes and styling for the application.
"""

# Dark theme color palette
DARK_THEME = {
    'background': '#1a1a1a',
    'surface': '#2d2d2d',
    'surface_light': '#3d3d3d',
    'primary': '#4ECDC4',
    'secondary': '#45B7D1',
    'accent': '#FF6B6B',
    'text': '#ffffff',
    'text_secondary': '#aaaaaa',
    'border': '#404040',
    'success': '#10B981',
    'warning': '#F59E0B',
    'error': '#EF4444',
}

# EEG-specific colors
EEG_COLORS = {
    # Metric colors
    'engagement': '#FF6B6B',
    'focus': '#4ECDC4',
    'relaxation': '#45B7D1',

    # Frequency band colors
    'delta': '#8B5CF6',
    'theta': '#06B6D4',
    'alpha': '#10B981',
    'beta': '#F59E0B',
    'gamma': '#EF4444',

    # Signal trace colors (cycle through)
    'traces': [
        '#FFB400', '#00C8FF', '#00DC78', '#DC00B4',
        '#FF5050', '#8C8CFF', '#8CFF8C', '#FFC88C',
    ],

    # Brain region colors
    'frontal': '#FF6B6B',
    'central': '#4ECDC4',
    'parietal': '#45B7D1',
}

# QDarkStyle custom overrides
QDARKSTYLE_OVERRIDES = """
QMainWindow {
    background-color: #1a1a1a;
}

QDockWidget {
    border: 1px solid #404040;
    titlebar-close-icon: url(close.png);
}

QDockWidget::title {
    background-color: #2d2d2d;
    padding: 6px;
    font-weight: bold;
}

QTabWidget::pane {
    border: 1px solid #404040;
    background-color: #1a1a1a;
}

QTabBar::tab {
    background-color: #2d2d2d;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}

QTabBar::tab:selected {
    background-color: #4ECDC4;
    color: #1a1a1a;
}

QProgressBar {
    border: 1px solid #404040;
    border-radius: 4px;
    background-color: #1a1a1a;
    text-align: center;
}

QProgressBar::chunk {
    border-radius: 3px;
}

QSlider::groove:horizontal {
    border: 1px solid #404040;
    height: 8px;
    background: #1a1a1a;
    border-radius: 4px;
}

QSlider::handle:horizontal {
    background: #4ECDC4;
    width: 18px;
    margin: -5px 0;
    border-radius: 9px;
}

QComboBox {
    background-color: #2d2d2d;
    border: 1px solid #404040;
    border-radius: 4px;
    padding: 5px;
}

QPushButton {
    background-color: #2d2d2d;
    border: 1px solid #404040;
    border-radius: 4px;
    padding: 8px 16px;
}

QPushButton:hover {
    background-color: #3d3d3d;
    border-color: #4ECDC4;
}

QPushButton:pressed {
    background-color: #4ECDC4;
    color: #1a1a1a;
}

QPushButton:disabled {
    background-color: #1a1a1a;
    color: #666666;
}
"""


def get_trace_color(channel_index: int) -> tuple:
    """Get RGB color tuple for a channel trace."""
    colors = EEG_COLORS['traces']
    hex_color = colors[channel_index % len(colors)]
    # Convert hex to RGB tuple
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def get_band_color(band_name: str) -> str:
    """Get hex color for a frequency band."""
    return EEG_COLORS.get(band_name.lower(), '#ffffff')


def get_metric_color(metric_name: str) -> str:
    """Get hex color for a cognitive metric."""
    return EEG_COLORS.get(metric_name.lower(), '#ffffff')


def apply_dark_theme(widget):
    """Apply dark theme stylesheet to a widget."""
    try:
        import qdarkstyle
        stylesheet = qdarkstyle.load_stylesheet_pyqt5()
        # Add our custom overrides
        stylesheet += QDARKSTYLE_OVERRIDES
        widget.setStyleSheet(stylesheet)
    except ImportError:
        # QDarkStyle not available, use basic dark style
        widget.setStyleSheet(QDARKSTYLE_OVERRIDES)


def get_colormap(name: str = 'viridis') -> list:
    """
    Get a list of hex colors for a colormap.

    Args:
        name: Colormap name ('viridis', 'plasma', 'jet', 'coolwarm')

    Returns:
        List of 256 hex color strings
    """
    # Pre-defined colormaps (256 colors each)
    colormaps = {
        'viridis': _generate_viridis(),
        'plasma': _generate_plasma(),
        'jet': _generate_jet(),
        'coolwarm': _generate_coolwarm(),
    }
    return colormaps.get(name, colormaps['viridis'])


def _generate_viridis():
    """Generate viridis-like colormap."""
    colors = []
    for i in range(256):
        t = i / 255.0
        # Approximate viridis colors
        r = int(255 * (0.267 + 0.329 * t + 0.471 * t**2 - 0.067 * t**3))
        g = int(255 * (0.004 + 0.873 * t - 0.471 * t**2 + 0.094 * t**3))
        b = int(255 * (0.329 + 0.471 * t - 0.471 * t**2 + 0.171 * t**3))
        r, g, b = max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))
        colors.append(f'#{r:02x}{g:02x}{b:02x}')
    return colors


def _generate_plasma():
    """Generate plasma-like colormap."""
    colors = []
    for i in range(256):
        t = i / 255.0
        r = int(255 * (0.050 + 0.929 * t - 0.329 * t**2 + 0.350 * t**3))
        g = int(255 * (0.029 + 0.071 * t + 0.971 * t**2 - 0.571 * t**3))
        b = int(255 * (0.529 + 0.471 * t - 1.171 * t**2 + 0.671 * t**3))
        r, g, b = max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))
        colors.append(f'#{r:02x}{g:02x}{b:02x}')
    return colors


def _generate_jet():
    """Generate jet colormap."""
    colors = []
    for i in range(256):
        t = i / 255.0
        if t < 0.125:
            r, g, b = 0, 0, 0.5 + 4 * t
        elif t < 0.375:
            r, g, b = 0, 4 * (t - 0.125), 1
        elif t < 0.625:
            r, g, b = 4 * (t - 0.375), 1, 1 - 4 * (t - 0.375)
        elif t < 0.875:
            r, g, b = 1, 1 - 4 * (t - 0.625), 0
        else:
            r, g, b = 1 - 4 * (t - 0.875), 0, 0
        r, g, b = int(255 * max(0, min(1, r))), int(255 * max(0, min(1, g))), int(255 * max(0, min(1, b)))
        colors.append(f'#{r:02x}{g:02x}{b:02x}')
    return colors


def _generate_coolwarm():
    """Generate coolwarm colormap."""
    colors = []
    for i in range(256):
        t = i / 255.0
        if t < 0.5:
            # Cool (blue) side
            s = t * 2
            r = int(255 * (0.23 + 0.54 * s))
            g = int(255 * (0.30 + 0.54 * s))
            b = int(255 * (0.75 + 0.22 * s))
        else:
            # Warm (red) side
            s = (t - 0.5) * 2
            r = int(255 * (0.77 + 0.23 * s - 0.23 * s**2))
            g = int(255 * (0.84 - 0.54 * s))
            b = int(255 * (0.97 - 0.67 * s))
        r, g, b = max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))
        colors.append(f'#{r:02x}{g:02x}{b:02x}')
    return colors


# Add metric colors to DARK_THEME for convenience
DARK_THEME.update({
    'engagement': EEG_COLORS['engagement'],
    'focus': EEG_COLORS['focus'],
    'relaxation': EEG_COLORS['relaxation'],
    'text_disabled': '#666666',
})
