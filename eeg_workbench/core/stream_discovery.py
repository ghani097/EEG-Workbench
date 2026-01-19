"""
LSL Stream Discovery - Find available LSL streams on the network.
"""

from dataclasses import dataclass
from typing import List, Optional

# pylsl is optional - only needed at runtime
PYLSL_AVAILABLE = False
try:
    from pylsl import resolve_streams, StreamInfo
    PYLSL_AVAILABLE = True
except ImportError:
    resolve_streams = None
    StreamInfo = None


@dataclass
class StreamInfoLite:
    """Lightweight container for LSL stream information."""
    name: str
    type: str  # Changed from stype for compatibility
    source_id: str
    channel_count: int  # Changed from n_channels
    sample_rate: float  # Changed from nominal_srate
    hostname: str = "localhost"
    uid: str = ""
    handle: object = None  # pylsl.StreamInfo

    def __str__(self) -> str:
        return f"{self.name} | {self.type} | ch={self.channel_count} | sr={self.sample_rate:.1f}"

    @property
    def display_name(self) -> str:
        """Return formatted display name for UI."""
        return f"{self.name}  |  {self.type}  |  ch={self.channel_count}  |  sr={self.sample_rate:.1f}"

    # Aliases for backward compatibility
    @property
    def stype(self) -> str:
        return self.type

    @property
    def n_channels(self) -> int:
        return self.channel_count

    @property
    def nominal_srate(self) -> float:
        return self.sample_rate


def discover_streams(timeout: float = 2.0) -> List[StreamInfoLite]:
    """
    Discover all available LSL streams on the network.

    Args:
        timeout: How long to wait for stream discovery (seconds)

    Returns:
        List of StreamInfoLite objects representing available streams
    """
    if not PYLSL_AVAILABLE:
        print("Warning: pylsl not available, cannot discover streams")
        return []

    streams = resolve_streams(wait_time=timeout)
    out: List[StreamInfoLite] = []

    for s in streams:
        try:
            name = s.name() or "<noname>"
            stype = s.type() or "<notype>"
            sid = s.source_id() or ""
            ch = s.channel_count()
            sr = s.nominal_srate()
            hostname = s.hostname() if hasattr(s, 'hostname') else "unknown"
            uid = s.uid() if hasattr(s, 'uid') else sid
            out.append(
                StreamInfoLite(
                    name=name,
                    type=stype,
                    source_id=sid,
                    channel_count=ch,
                    sample_rate=sr,
                    hostname=hostname,
                    uid=uid,
                    handle=s,
                )
            )
        except Exception:
            # Skip malformed entries
            continue

    return out
