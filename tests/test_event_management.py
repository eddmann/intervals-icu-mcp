"""Tests for event management tools."""

import json
from unittest.mock import MagicMock

from httpx import Response

from intervals_icu_mcp.tools.event_management import (
    bulk_create_events,
    create_event,
    duplicate_event,
    update_event,
)


def _ctx(mock_config):
    ctx = MagicMock()
    ctx.get_state.return_value = mock_config
    return ctx


def _event_response(**overrides):
    payload = {
        "id": 1,
        "start_date_local": "2026-09-17T00:00:00",
        "name": "Threshold intervals",
        "category": "WORKOUT",
        "type": "Run",
    }
    payload.update(overrides)
    return payload


class TestCreateEventDates:
    """The API returns HTTP 422 for a bare YYYY-MM-DD start date."""

    async def test_sends_timestamp_not_bare_date(self, mock_config, respx_mock):
        route = respx_mock.post("/athlete/i123456/events").mock(
            return_value=Response(200, json=_event_response())
        )

        await create_event(
            start_date="2026-09-17",
            name="Threshold intervals",
            category="WORKOUT",
            ctx=_ctx(mock_config),
        )

        sent = json.loads(route.calls.last.request.content)
        assert sent["start_date_local"] == "2026-09-17T00:00:00"

    async def test_accepts_a_full_timestamp_from_the_caller(self, mock_config, respx_mock):
        route = respx_mock.post("/athlete/i123456/events").mock(
            return_value=Response(200, json=_event_response())
        )

        result = await create_event(
            start_date="2026-09-17T06:30:00",
            name="Threshold intervals",
            category="WORKOUT",
            ctx=_ctx(mock_config),
        )

        assert "error" not in json.loads(result)
        sent = json.loads(route.calls.last.request.content)
        assert sent["start_date_local"] == "2026-09-17T06:30:00"

    async def test_rejects_an_unparseable_date(self, mock_config):
        result = await create_event(
            start_date="17/09/2026",
            name="Threshold intervals",
            category="WORKOUT",
            ctx=_ctx(mock_config),
        )

        assert json.loads(result)["error"]["type"] == "validation_error"


class TestEventCategories:
    """Categories must match the API enum, which uses RACE_A/B/C rather than RACE."""

    async def test_accepts_a_race_category(self, mock_config, respx_mock):
        route = respx_mock.post("/athlete/i123456/events").mock(
            return_value=Response(200, json=_event_response(category="RACE_A"))
        )

        result = await create_event(
            start_date="2026-12-06",
            name="30K Race",
            category="RACE_A",
            ctx=_ctx(mock_config),
        )

        assert "error" not in json.loads(result)
        assert json.loads(route.calls.last.request.content)["category"] == "RACE_A"

    async def test_rejects_a_category_the_api_does_not_define(self, mock_config):
        result = await create_event(
            start_date="2026-12-06",
            name="30K Race",
            category="GOAL",
            ctx=_ctx(mock_config),
        )

        assert json.loads(result)["error"]["type"] == "validation_error"


class TestUpdateAndDuplicateDates:
    """The same normalisation applies to every write path."""

    async def test_update_sends_timestamp(self, mock_config, respx_mock):
        route = respx_mock.put("/athlete/i123456/events/1").mock(
            return_value=Response(200, json=_event_response())
        )

        await update_event(event_id=1, start_date="2026-09-18", ctx=_ctx(mock_config))

        assert json.loads(route.calls.last.request.content)["start_date_local"] == (
            "2026-09-18T00:00:00"
        )

    async def test_duplicate_sends_timestamp(self, mock_config, respx_mock):
        route = respx_mock.post("/athlete/i123456/events/1/duplicate").mock(
            return_value=Response(200, json=_event_response(id=2))
        )

        await duplicate_event(event_id=1, new_date="2026-09-24", ctx=_ctx(mock_config))

        assert json.loads(route.calls.last.request.content)["start_date_local"] == (
            "2026-09-24T00:00:00"
        )


class TestBulkCreateEvents:
    """Bulk writes go through the same validation and normalisation."""

    async def test_normalises_every_event_date(self, mock_config, respx_mock):
        route = respx_mock.post("/athlete/i123456/events/bulk").mock(
            return_value=Response(
                200,
                json=[
                    _event_response(),
                    _event_response(id=2, start_date_local="2026-09-19T00:00:00"),
                ],
            )
        )

        events = json.dumps(
            [
                {"start_date_local": "2026-09-17", "name": "Intervals", "category": "WORKOUT"},
                {"start_date_local": "2026-09-19", "name": "Easy 6km", "category": "WORKOUT"},
            ]
        )
        result = await bulk_create_events(events=events, ctx=_ctx(mock_config))

        assert "error" not in json.loads(result)
        sent = json.loads(route.calls.last.request.content)
        assert [e["start_date_local"] for e in sent] == [
            "2026-09-17T00:00:00",
            "2026-09-19T00:00:00",
        ]

    async def test_reports_which_event_has_a_bad_date(self, mock_config):
        events = json.dumps(
            [
                {"start_date_local": "2026-09-17", "name": "Intervals", "category": "WORKOUT"},
                {"start_date_local": "nonsense", "name": "Easy 6km", "category": "WORKOUT"},
            ]
        )
        result = await bulk_create_events(events=events, ctx=_ctx(mock_config))

        error = json.loads(result)["error"]
        assert error["type"] == "validation_error"
        assert "Event 1" in error["message"]
