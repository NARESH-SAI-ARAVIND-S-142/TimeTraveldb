"""
TimeTravel.db — Natural Language Time Parser

Converts human-readable time expressions into ISO 8601 timestamps.

Primary path: Uses Ollama (local LLM) for flexible NL understanding.
Fallback path: Regex-based parser for common patterns when Ollama is down.

Examples:
  "3 weeks ago"        → 2024-01-10T09:00:00
  "yesterday"          → 2024-01-30T00:00:00
  "before the deploy"  → parsed by LLM contextually
  "last friday"        → parsed by LLM contextually
"""

import re
import os
import logging
from datetime import datetime, timedelta
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")


async def parse_nl_time(nl_input: str) -> dict:
    """
    Parse a natural language time expression into an ISO timestamp.
    
    Args:
        nl_input: Human-readable time string (e.g., "3 days ago")
    
    Returns:
        dict with keys:
            - timestamp: ISO 8601 string
            - input: the original NL input
            - method: "ollama" or "fallback"
    """
    # Try Ollama first
    timestamp = await _parse_with_ollama(nl_input)
    if timestamp:
        return {
            "timestamp": timestamp,
            "input": nl_input,
            "method": "ollama",
        }

    # Fall back to manual parsing
    timestamp = _parse_manually(nl_input)
    return {
        "timestamp": timestamp,
        "input": nl_input,
        "method": "fallback",
    }


async def _parse_with_ollama(nl_input: str) -> Optional[str]:
    """
    Use Ollama LLM to parse natural language time into ISO timestamp.
    Returns None if Ollama is unavailable or returns invalid output.
    """
    now = datetime.now()
    prompt = (
        f"Current datetime: {now.isoformat()}\n"
        f'The user said: "{nl_input}"\n'
        f"Convert this relative time expression to an exact ISO 8601 datetime string.\n"
        f"Reply with ONLY the datetime string in format: YYYY-MM-DDTHH:MM:SS\n"
        f"No explanation. No extra text. Just the timestamp."
    )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{OLLAMA_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                },
            )
            response.raise_for_status()
            data = response.json()
            raw = data.get("response", "").strip()

            # Validate the response is a valid ISO timestamp
            timestamp = _extract_timestamp(raw)
            if timestamp:
                logger.info(f"Ollama parsed '{nl_input}' → {timestamp}")
                return timestamp
            else:
                logger.warning(f"Ollama returned invalid timestamp: '{raw}'")
                return None

    except (httpx.ConnectError, httpx.TimeoutException) as e:
        logger.info(f"Ollama unavailable ({e.__class__.__name__}), using fallback")
        return None
    except Exception as e:
        logger.warning(f"Ollama error: {e}")
        return None


def _extract_timestamp(raw: str) -> Optional[str]:
    """
    Extract a valid ISO timestamp from LLM output.
    The LLM might include extra text, so we search for the pattern.
    """
    pattern = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
    match = re.search(pattern, raw)
    if match:
        ts = match.group(0)
        try:
            datetime.fromisoformat(ts)
            return ts
        except ValueError:
            return None
    return None


def _parse_manually(nl_input: str) -> str:
    """
    Fallback parser using regex patterns for common time expressions.
    
    Supported patterns:
      - "N days/weeks/hours/minutes ago"
      - "yesterday" / "today"
      - "last week" / "last month"
      - "N months ago"
      - ISO timestamp passthrough
    """
    now = datetime.now()
    text = nl_input.strip().lower()

    # Direct ISO timestamp passthrough
    trimmed = nl_input.strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}", trimmed):
        try:
            datetime.fromisoformat(trimmed)
            return trimmed
        except ValueError:
            pass

    # "N <unit> ago" patterns
    ago_match = re.match(r"(\d+)\s+(second|minute|hour|day|week|month|year)s?\s+ago", text)
    if ago_match:
        n = int(ago_match.group(1))
        unit = ago_match.group(2)
        delta = _unit_to_timedelta(n, unit)
        return (now - delta).strftime("%Y-%m-%dT%H:%M:%S")

    # Named patterns
    named_patterns = {
        "yesterday":    timedelta(days=1),
        "today":        timedelta(days=0),
        "last week":    timedelta(weeks=1),
        "last month":   timedelta(days=30),
        "last year":    timedelta(days=365),
        "an hour ago":  timedelta(hours=1),
        "a week ago":   timedelta(weeks=1),
        "a month ago":  timedelta(days=30),
        "a year ago":   timedelta(days=365),
    }

    for pattern, delta in named_patterns.items():
        if text == pattern:
            return (now - delta).strftime("%Y-%m-%dT%H:%M:%S")

    # If nothing matches, return current time
    logger.warning(f"Could not parse time expression: '{nl_input}', returning now()")
    return now.strftime("%Y-%m-%dT%H:%M:%S")


def _unit_to_timedelta(n: int, unit: str) -> timedelta:
    """Convert a number and unit string to a timedelta."""
    unit_map = {
        "second":  timedelta(seconds=n),
        "minute":  timedelta(minutes=n),
        "hour":    timedelta(hours=n),
        "day":     timedelta(days=n),
        "week":    timedelta(weeks=n),
        "month":   timedelta(days=n * 30),
        "year":    timedelta(days=n * 365),
    }
    return unit_map.get(unit, timedelta(days=n))


def check_ollama_status() -> bool:
    """Check if Ollama is running and accessible (sync version for health check)."""
    try:
        response = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=3.0)
        return response.status_code == 200
    except Exception:
        return False
