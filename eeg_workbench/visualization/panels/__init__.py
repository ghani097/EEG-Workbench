# Visualization panels - lazy imports
def __getattr__(name):
    if name == 'DashboardPanel':
        from .dashboard_panel import DashboardPanel
        return DashboardPanel
    elif name == 'SignalPanel':
        from .signal_panel import SignalPanel
        return SignalPanel
    elif name == 'ConnectivityPanel':
        from .connectivity_panel import ConnectivityPanel
        return ConnectivityPanel
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
