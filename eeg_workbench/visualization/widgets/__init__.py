# Visualization widgets - lazy imports
def __getattr__(name):
    if name == 'SignalPlotWidget':
        from .signal_plot import SignalPlotWidget
        return SignalPlotWidget
    elif name == 'Topoplot2D':
        from .topoplot_2d import Topoplot2D
        return Topoplot2D
    elif name == 'Topoplot3D':
        from .topoplot_3d import Topoplot3D
        return Topoplot3D
    elif name == 'MetricGauge':
        from .metric_gauge import MetricGauge
        return MetricGauge
    elif name == 'CircularGauge':
        from .metric_gauge import CircularGauge
        return CircularGauge
    elif name == 'BandPowerChart':
        from .bar_chart import BandPowerChart
        return BandPowerChart
    elif name == 'SpectrogramWidget':
        from .spectrogram import SpectrogramWidget
        return SpectrogramWidget
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
