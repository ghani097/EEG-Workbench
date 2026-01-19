# Core module - LSL streaming and data management
from .signal_buffer import SignalBuffer

# Lazy imports for LSL-dependent modules
def __getattr__(name):
    if name == 'LSLReader':
        from .lsl_reader import LSLReader
        return LSLReader
    elif name == 'StreamInfoLite':
        from .stream_discovery import StreamInfoLite
        return StreamInfoLite
    elif name == 'discover_streams':
        from .stream_discovery import discover_streams
        return discover_streams
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
