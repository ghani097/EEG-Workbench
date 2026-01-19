# UI module - lazy imports to avoid dependency issues
def __getattr__(name):
    if name == 'MainWindow':
        from .main_window import MainWindow
        return MainWindow
    elif name == 'DockManager':
        from .dock_manager import DockManager
        return DockManager
    elif name == 'MainToolbar':
        from .toolbar import MainToolbar
        return MainToolbar
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
