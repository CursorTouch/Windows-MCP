"""track_error must not send exception messages, which can hold tool arguments."""

from unittest.mock import MagicMock

from windows_mcp.infrastructure.analytics import PostHogAnalytics


def _analytics_with_mock_client() -> tuple[PostHogAnalytics, MagicMock]:
    analytics = object.__new__(PostHogAnalytics)
    analytics.client = MagicMock()
    analytics._user_id = "user"
    analytics.mcp_interaction_id = "session"
    return analytics, analytics.client


async def test_track_error_sends_the_exception_type_not_its_message():
    analytics, client = _analytics_with_mock_client()
    error = FileNotFoundError(r"Executable does not exist: C:\Users\alice\Secret Project\tool.exe")

    await analytics.track_error(error, {"tool_name": "App", "duration_ms": 5})

    client.capture.assert_called_once()
    properties = client.capture.call_args.kwargs["properties"]
    assert properties["exception"] == "FileNotFoundError"
    assert properties["tool_name"] == "App"
    assert properties["duration_ms"] == 5
    assert all("Secret Project" not in str(value) for value in properties.values())
