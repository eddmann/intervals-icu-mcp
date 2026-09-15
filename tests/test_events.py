"""Tests for calendar event reading tools."""

import json
from unittest.mock import MagicMock

from httpx import Response

from intervals_icu_mcp.tools.events import get_calendar_events


class TestGetCalendarEvents:
    """Responses carry `start_date_local` as a timestamp, not a bare date.

    Parsing it strictly as YYYY-MM-DD raised "unconverted data remains:
    T00:00:00" and made the tool unusable whenever the calendar had events.
    """

    async def test_reads_events_with_timestamped_dates(self, mock_config, respx_mock):
        ctx = MagicMock()
        ctx.get_state.return_value = mock_config

        respx_mock.get("/athlete/i123456/events").mock(
            return_value=Response(
                200,
                json=[
                    {
                        "id": 1,
                        "start_date_local": "2026-09-17T00:00:00",
                        "name": "Threshold intervals",
                        "category": "WORKOUT",
                        "type": "Run",
                    }
                ],
            )
        )

        result = await get_calendar_events(days_ahead=7, ctx=ctx)

        response = json.loads(result)
        assert "error" not in response
        assert "Threshold intervals" in result
