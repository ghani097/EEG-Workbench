# Visualization module - lazy imports
def __getattr__(name):
    if name == 'SignalPlotWidget':
        from .widgets.signal_plot import SignalPlotWidget
        return SignalPlotWidget
    elif name == 'Topoplot2D':
        from .widgets.topoplot_2d import Topoplot2D
        return Topoplot2D
    elif name == 'MetricGauge':
        from .widgets.metric_gauge import MetricGauge
        return MetricGauge
    elif name == 'DashboardPanel':
        from .panels.dashboard_panel import DashboardPanel
        return DashboardPanel
    elif name == 'SignalPanel':
        from .panels.signal_panel import SignalPanel
        return SignalPanel
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
