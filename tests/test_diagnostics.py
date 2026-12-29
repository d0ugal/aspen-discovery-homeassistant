"""Unit tests for diagnostics, which end up in public bug reports."""

import asyncio
import json
from datetime import timedelta
from types import SimpleNamespace

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.aspen_discovery.const import DOMAIN
from custom_components.aspen_discovery.coordinator import AspenDiscoveryData
from custom_components.aspen_discovery.diagnostics import async_get_config_entry_diagnostics

ENTRY = SimpleNamespace(
    entry_id="entry1",
    title="Private Name @ private.example.org",
    data={"url": "https://private.example.org", "username": "PRIVATE", "password": "PRIVATE"},
)


def _diagnostics(data, error=None):
    coordinator = SimpleNamespace(
        data=data,
        last_exception=error,
        last_update_success=error is None,
        update_interval=timedelta(hours=3),
    )
    hass = SimpleNamespace(data={DOMAIN: {"entry1": coordinator}})
    return asyncio.run(async_get_config_entry_diagnostics(hass, ENTRY))


def test_reports_counts_without_personal_details():
    result = _diagnostics(AspenDiscoveryData({"totalFines": 12.34}, [{"title": "Private"}]))

    assert result["summary_fields"] == ["totalFines"]
    assert result["checkouts"] == 1
    dumped = json.dumps(result).lower()
    assert "private" not in dumped
    assert "12.34" not in dumped


@pytest.mark.parametrize(
    ("error", "expected"),
    [(UpdateFailed("HTTP 500"), "HTTP 500"), (ValueError("https://private"), "ValueError")],
)
def test_reports_the_last_error(error, expected):
    result = _diagnostics(None, error)

    assert result["last_error"] == expected
    assert result["checkouts"] is None
