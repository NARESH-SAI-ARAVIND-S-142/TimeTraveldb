"""
Tests for the Natural Language Time Parser

These tests verify both the manual fallback parser and the Ollama
integration (with mocked HTTP calls).
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime, timedelta

from backend.core.time_parser import (
    parse_nl_time,
    _parse_manually,
    _extract_timestamp,
    check_ollama_status,
)


class TestManualParser:
    """Tests for the regex-based fallback parser."""

    def test_n_days_ago(self):
        """'3 days ago' should return a timestamp ~3 days in the past."""
        result = _parse_manually("3 days ago")
        parsed = datetime.fromisoformat(result)
        expected = datetime.now() - timedelta(days=3)
        # Allow 5 seconds of tolerance for test execution time
        assert abs((parsed - expected).total_seconds()) < 5

    def test_n_weeks_ago(self):
        """'2 weeks ago' should return a timestamp ~14 days in the past."""
        result = _parse_manually("2 weeks ago")
        parsed = datetime.fromisoformat(result)
        expected = datetime.now() - timedelta(weeks=2)
        assert abs((parsed - expected).total_seconds()) < 5

    def test_n_hours_ago(self):
        """'5 hours ago' should return a timestamp ~5 hours in the past."""
        result = _parse_manually("5 hours ago")
        parsed = datetime.fromisoformat(result)
        expected = datetime.now() - timedelta(hours=5)
        assert abs((parsed - expected).total_seconds()) < 5

    def test_yesterday(self):
        """'yesterday' should return a timestamp ~1 day in the past."""
        result = _parse_manually("yesterday")
        parsed = datetime.fromisoformat(result)
        expected = datetime.now() - timedelta(days=1)
        assert abs((parsed - expected).total_seconds()) < 5

    def test_last_week(self):
        """'last week' should return a timestamp ~7 days in the past."""
        result = _parse_manually("last week")
        parsed = datetime.fromisoformat(result)
        expected = datetime.now() - timedelta(weeks=1)
        assert abs((parsed - expected).total_seconds()) < 5

    def test_iso_passthrough(self):
        """A valid ISO timestamp should be returned as-is."""
        iso = "2024-06-15T14:30:00"
        result = _parse_manually(iso)
        assert result == iso

    def test_unknown_expression_returns_now(self):
        """An unrecognized expression should fall back to current time."""
        result = _parse_manually("before the big bang")
        parsed = datetime.fromisoformat(result)
        assert abs((parsed - datetime.now()).total_seconds()) < 5

    def test_case_insensitive(self):
        """Parser should handle mixed case input."""
        result = _parse_manually("Yesterday")
        parsed = datetime.fromisoformat(result)
        expected = datetime.now() - timedelta(days=1)
        assert abs((parsed - expected).total_seconds()) < 5


class TestExtractTimestamp:
    """Tests for the timestamp extraction from LLM output."""

    def test_clean_timestamp(self):
        """A clean ISO timestamp should be extracted."""
        assert _extract_timestamp("2024-06-15T14:30:00") == "2024-06-15T14:30:00"

    def test_timestamp_with_surrounding_text(self):
        """Timestamp embedded in text should be extracted."""
        raw = "The timestamp would be 2024-06-15T14:30:00 based on your input."
        assert _extract_timestamp(raw) == "2024-06-15T14:30:00"

    def test_no_timestamp_returns_none(self):
        """If no timestamp pattern found, return None."""
        assert _extract_timestamp("I don't understand") is None

    def test_invalid_date_returns_none(self):
        """An invalid date (e.g., month 99) should return None."""
        assert _extract_timestamp("2024-99-99T99:99:99") is None


@pytest.mark.asyncio
class TestParseNlTime:
    """Tests for the main parse_nl_time function with mocked Ollama."""

    async def test_fallback_when_ollama_down(self):
        """When Ollama is unavailable, should use fallback parser."""
        with patch("backend.core.time_parser._parse_with_ollama", new_callable=AsyncMock) as mock:
            mock.return_value = None  # Simulate Ollama being down
            result = await parse_nl_time("3 days ago")

            assert result["method"] == "fallback"
            assert result["input"] == "3 days ago"
            # Verify the timestamp is valid
            datetime.fromisoformat(result["timestamp"])

    async def test_ollama_success(self):
        """When Ollama returns a valid timestamp, use it."""
        with patch("backend.core.time_parser._parse_with_ollama", new_callable=AsyncMock) as mock:
            mock.return_value = "2024-06-15T14:30:00"
            result = await parse_nl_time("last tuesday")

            assert result["method"] == "ollama"
            assert result["timestamp"] == "2024-06-15T14:30:00"

    async def test_original_input_preserved(self):
        """The original NL input should always be preserved in the response."""
        with patch("backend.core.time_parser._parse_with_ollama", new_callable=AsyncMock) as mock:
            mock.return_value = None
            result = await parse_nl_time("before the deploy")

            assert result["input"] == "before the deploy"
