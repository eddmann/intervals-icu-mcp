"""Date helpers for the Intervals.icu API.

The API is asymmetric about dates on calendar events: it *returns*
``start_date_local`` as a local timestamp (``2026-09-17T00:00:00``) but
*rejects* a bare ``2026-09-17`` on write with HTTP 422. These helpers keep
that quirk in one place.
"""

from datetime import date, datetime

__all__ = ["to_api_datetime", "parse_api_date", "InvalidDateError"]

_DATE_FMT = "%Y-%m-%d"


class InvalidDateError(ValueError):
    """Raised when a value cannot be read as a date or local timestamp."""


def to_api_datetime(value: str) -> str:
    """Normalise a date for sending to the API.

    Accepts ``YYYY-MM-DD`` or ``YYYY-MM-DDTHH:MM:SS`` and always returns a
    local timestamp, because the API rejects a bare date on write.

    Raises:
        InvalidDateError: If the value is neither format.
    """
    parsed = parse_api_date(value)
    if "T" in value:
        # Preserve a caller-supplied time of day.
        return value
    return f"{parsed.isoformat()}T00:00:00"


def parse_api_date(value: str) -> date:
    """Read a date from an API value.

    Accepts both ``YYYY-MM-DD`` and ``YYYY-MM-DDTHH:MM:SS``, since responses
    use the latter and callers commonly pass the former.

    Raises:
        InvalidDateError: If the value is neither format.
    """
    if not isinstance(value, str):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise InvalidDateError(f"Expected a date string, got {type(value).__name__}")
    try:
        return datetime.strptime(value.split("T")[0], _DATE_FMT).date()
    except ValueError as exc:
        raise InvalidDateError(
            f"Invalid date format: {value!r}. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS."
        ) from exc
