"""Tests for sport settings tools."""

import json

import pytest
from httpx import Response

from intervals_icu_mcp.auth import ICUConfig
from intervals_icu_mcp.tools.sport_settings import get_sport_settings, update_sport_settings

RUN_SETTINGS = {
    "id": 2,
    "types": ["Run", "VirtualRun", "TrailRun"],
    "lthr": 172,
    "threshold_pace": 3.3333333,
    "pace_units": "MINS_KM",
}


@pytest.fixture(autouse=True)
def _use_mock_config(monkeypatch):
    """These tools read credentials via load_config() rather than the context.

    validate_credentials() treats the athlete id "i123456" as an unset
    placeholder, so this fixture uses a different one.
    """
    config = ICUConfig(
        intervals_icu_api_key="test_api_key_12345",
        intervals_icu_athlete_id="i999999",
    )
    monkeypatch.setattr("intervals_icu_mcp.tools.sport_settings.load_config", lambda: config)


class TestGetSportSettings:
    """The API returns `types` and `threshold_pace`, not `type`/`pace_threshold`."""

    async def test_reads_types_and_threshold_pace(self, respx_mock):
        respx_mock.get("/athlete/i999999/sport-settings").mock(
            return_value=Response(200, json=[RUN_SETTINGS])
        )

        result = await get_sport_settings()

        settings = json.loads(result)["data"]["sport_settings"][0]
        assert settings["types"] == ["Run", "VirtualRun", "TrailRun"]
        assert settings["threshold_pace"] == "5:00 /km"
        assert settings["threshold_pace_mps"] == 3.3333333
        assert settings["lthr_bpm"] == 172


class TestUpdateSportSettings:
    """Writes must send `threshold_pace` in m/s, not `pace_threshold` in min/km."""

    async def test_converts_pace_to_speed_on_write(self, respx_mock):
        route = respx_mock.put("/athlete/i999999/sport-settings/2").mock(
            return_value=Response(200, json=RUN_SETTINGS)
        )

        await update_sport_settings(sport_id=2, pace_threshold=5.0)

        sent = json.loads(route.calls.last.request.content)
        assert "pace_threshold" not in sent
        assert sent["threshold_pace"] == 1000 / 300

    async def test_sends_lthr_not_fthr(self, respx_mock):
        route = respx_mock.put("/athlete/i999999/sport-settings/2").mock(
            return_value=Response(200, json=RUN_SETTINGS)
        )

        await update_sport_settings(sport_id=2, lthr=172)

        sent = json.loads(route.calls.last.request.content)
        assert sent == {"lthr": 172}

    async def test_rejects_a_non_positive_pace(self, mock_config):
        result = await update_sport_settings(sport_id=2, pace_threshold=0)

        assert json.loads(result)["error"]["type"] == "validation_error"
