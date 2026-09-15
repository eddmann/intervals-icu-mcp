"""Tests for unit conversion helpers."""

import pytest

from intervals_icu_mcp.units import format_threshold_pace, pace_per_km_to_speed


class TestFormatThresholdPace:
    """threshold_pace comes back from the API as a speed in m/s."""

    def test_formats_metric_pace(self):
        # 3.3333 m/s is 5:00 per km
        assert format_threshold_pace(3.3333333, "MINS_KM") == "5:00 /km"

    def test_defaults_to_metric_when_units_missing(self):
        assert format_threshold_pace(3.3333333, None) == "5:00 /km"

    def test_formats_imperial_pace(self):
        assert format_threshold_pace(3.3333333, "MINS_MILE") == "8:03 /mi"

    def test_formats_swim_pace(self):
        # 1.25 m/s is 1:20 per 100m
        assert format_threshold_pace(1.25, "SECS_100M") == "1:20 /100m"

    def test_rejects_non_positive_speed(self):
        with pytest.raises(ValueError):
            format_threshold_pace(0, "MINS_KM")


class TestPacePerKmToSpeed:
    """Writes take a min/km pace and must send m/s."""

    def test_converts_pace_to_speed(self):
        assert pace_per_km_to_speed(5.0) == pytest.approx(3.3333333)

    def test_round_trips_with_formatter(self):
        assert format_threshold_pace(pace_per_km_to_speed(4.5), "MINS_KM") == "4:30 /km"

    def test_rejects_non_positive_pace(self):
        with pytest.raises(ValueError):
            pace_per_km_to_speed(0)
