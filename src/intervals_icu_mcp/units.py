"""Unit conversions for Intervals.icu values.

The API stores ``threshold_pace`` as a speed in metres per second regardless
of the athlete's display preference (``pace_units``), so conversion to and
from human-readable pace lives here.
"""

__all__ = ["format_threshold_pace", "pace_per_km_to_speed"]

_METRES_PER_MILE = 1609.344
_METRES_PER_100Y = 91.44


def format_threshold_pace(speed_mps: float, pace_units: str | None) -> str:
    """Render a speed in m/s as a pace string in the athlete's units."""
    if speed_mps <= 0:
        raise ValueError("Speed must be greater than zero.")

    units = (pace_units or "MINS_KM").upper()
    if units == "MINS_MILE":
        secs, suffix = _METRES_PER_MILE / speed_mps, "/mi"
    elif units == "SECS_100M":
        secs, suffix = 100 / speed_mps, "/100m"
    elif units == "SECS_100Y":
        secs, suffix = _METRES_PER_100Y / speed_mps, "/100y"
    else:
        secs, suffix = 1000 / speed_mps, "/km"

    minutes, seconds = divmod(int(round(secs)), 60)
    return f"{minutes}:{seconds:02d} {suffix}"


def pace_per_km_to_speed(minutes_per_km: float) -> float:
    """Convert a min/km pace into the m/s speed the API expects."""
    if minutes_per_km <= 0:
        raise ValueError("Threshold pace must be greater than zero.")
    return 1000 / (minutes_per_km * 60)
