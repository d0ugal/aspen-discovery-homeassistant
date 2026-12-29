"""Unit tests for the coordinator and the entities that use it."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.aspen_discovery.api import (
    AspenDiscoveryBlockedError,
    AspenDiscoveryConnectionError,
)
from custom_components.aspen_discovery.calendar import AspenDiscoveryCalendar
from custom_components.aspen_discovery.coordinator import (
    RETRY_INTERVAL,
    UPDATE_INTERVAL,
    AspenDiscoveryCoordinator,
    AspenDiscoveryData,
)
from custom_components.aspen_discovery.sensor import SENSOR_DESCRIPTIONS, AspenDiscoverySensor

ENTRY = SimpleNamespace(
    entry_id="entry1",
    title="Library",
    data={"url": "https://catalogue.example.org", "username": "card", "password": "pin"},
)


@pytest.fixture
def issues():
    with patch("custom_components.aspen_discovery.coordinator.ir") as issue_registry:
        yield issue_registry


def _coordinator(login):
    coordinator = AspenDiscoveryCoordinator(None, ENTRY)
    coordinator.client = Mock(
        login=login,
        get_ils_summary=AsyncMock(return_value={"numCheckedOut": 2}),
        get_checkouts=AsyncMock(return_value=[]),
    )
    return coordinator


def test_blocked_library_is_reported_and_clears_when_access_returns(issues):
    coordinator = _coordinator(AsyncMock(side_effect=[AspenDiscoveryBlockedError, "Name"]))

    with pytest.raises(UpdateFailed):
        asyncio.run(coordinator._async_update_data())
    placeholders = issues.async_create_issue.call_args.kwargs["translation_placeholders"]
    assert placeholders == {"library": "catalogue.example.org"}
    assert coordinator.update_interval == UPDATE_INTERVAL

    assert asyncio.run(coordinator._async_update_data()).summary == {"numCheckedOut": 2}
    issues.async_delete_issue.assert_called_once()


def test_other_failures_are_retried_sooner(issues):
    coordinator = _coordinator(AsyncMock(side_effect=[AspenDiscoveryConnectionError, "Name"]))

    with pytest.raises(UpdateFailed):
        asyncio.run(coordinator._async_update_data())
    assert coordinator.update_interval == RETRY_INTERVAL
    issues.async_create_issue.assert_not_called()

    asyncio.run(coordinator._async_update_data())
    assert coordinator.update_interval == UPDATE_INTERVAL


def test_entities_cope_with_no_data_yet():
    coordinator = _coordinator(AsyncMock())

    assert AspenDiscoverySensor(coordinator, ENTRY, SENSOR_DESCRIPTIONS[0]).native_value is None
    calendar = AspenDiscoveryCalendar(coordinator, ENTRY)
    assert calendar.event is None
    assert not calendar.available


def test_calendar_is_unavailable_when_checkouts_are_unknown():
    coordinator = _coordinator(AsyncMock())
    calendar = AspenDiscoveryCalendar(coordinator, ENTRY)

    coordinator.data = AspenDiscoveryData(checkouts=None)
    assert not calendar.available
    coordinator.data = AspenDiscoveryData(checkouts=[])
    assert calendar.available
