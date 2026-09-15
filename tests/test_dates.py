"""Tests for date handling helpers."""

from datetime import date

import pytest

from intervals_icu_mcp.dates import InvalidDateError, parse_api_date, to_api_datetime


class TestToApiDatetime:
    """The API rejects a bare date on write, so writes must send a timestamp."""

    def test_bare_date_gains_midnight_timestamp(self):
        assert to_api_datetime("2026-09-17") == "2026-09-17T00:00:00"

    def test_existing_timestamp_is_preserved(self):
        assert to_api_datetime("2026-09-17T06:30:00") == "2026-09-17T06:30:00"

    @pytest.mark.parametrize("value", ["17-09-2026", "2026/09/17", "not a date", ""])
    def test_rejects_unparseable_values(self, value):
        with pytest.raises(InvalidDateError):
            to_api_datetime(value)


class TestParseApiDate:
    """Responses return timestamps; callers commonly pass bare dates."""

    def test_parses_response_timestamp(self):
        assert parse_api_date("2026-09-17T00:00:00") == date(2026, 9, 17)

    def test_parses_bare_date(self):
        assert parse_api_date("2026-09-17") == date(2026, 9, 17)

    def test_rejects_unparseable_value(self):
        with pytest.raises(InvalidDateError):
            parse_api_date("2026-13-45")
