"""Tests for setting up, updating and unloading an account."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from custom_components.aspen_discovery import PLATFORMS
from custom_components.aspen_discovery.const import DOMAIN

from .conftest import BLOCKED, Library

BOOKS = "sensor.library_books_checked_out"
CALENDAR = "calendar.library_due_dates"


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.mark.parametrize("platform", PLATFORMS)
async def test_entities(
    hass: HomeAssistant,
    setup,
    entry: MockConfigEntry,
    platform,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("custom_components.aspen_discovery.PLATFORMS", [platform])
    await setup(entry)

    await snapshot_platform(hass, entity_registry, snapshot, entry.entry_id)


async def test_an_outage_is_retried_sooner_than_an_update(
    hass: HomeAssistant,
    setup,
    library: Library,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    library.respond("loginUser", status=500)
    await setup(entry)
    # Loaded, so that Home Assistant does not repeat the login every few minutes.
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(BOOKS).state == "unavailable"
    assert len(library.requests("loginUser")) == 1

    library.restore()
    await _tick(hass, freezer, timedelta(minutes=31))
    assert hass.states.get(BOOKS).state == "3"

    await _tick(hass, freezer, timedelta(minutes=31))
    assert len(library.requests("loginUser")) == 1


async def test_a_blocked_library_is_explained_until_access_returns(
    hass: HomeAssistant,
    setup,
    library: Library,
    entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
    freezer: FrozenDateTimeFactory,
) -> None:
    issue_id = "library_blocked_entry1"
    library.respond(**BLOCKED)
    await setup(entry)

    issue = issue_registry.async_get_issue(DOMAIN, issue_id)
    assert issue.translation_placeholders == {"library": "catalogue.example.org"}
    assert hass.states.get(BOOKS).state == "unavailable"

    # Only the library can lift the block, so do not keep trying.
    await _tick(hass, freezer, timedelta(minutes=31))
    assert len(library.requests("loginUser")) == 1

    library.restore()
    await _tick(hass, freezer, timedelta(hours=3))
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None
    assert hass.states.get(BOOKS).state == "3"


async def test_unloading(
    hass: HomeAssistant,
    setup,
    library: Library,
    entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    library.respond(**BLOCKED)
    await setup(entry)

    assert await hass.config_entries.async_unload(entry.entry_id)

    assert entry.state is ConfigEntryState.NOT_LOADED
    assert issue_registry.async_get_issue(DOMAIN, "library_blocked_entry1") is None


async def test_a_rejected_pin_asks_for_a_new_one(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    library.respond("loginUser", json={"result": {"success": False}})

    await setup(entry)

    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


async def test_unknown_checkouts_are_not_shown_as_none_borrowed(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    library.respond("getPatronCheckedOutItems", "getCheckouts", status=403)

    await setup(entry)

    assert hass.states.get(BOOKS).state == "3"
    assert hass.states.get(CALENDAR).state == "unavailable"


async def test_failures_do_not_log_personal_details(
    hass: HomeAssistant,
    setup,
    library: Library,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    library.respond("loginUser", exc=TimeoutError("CARD1 SECRET-PIN"))

    await setup(entry)

    ours = "\n".join(r.getMessage() for r in caplog.records if "aspen_discovery" in r.name)
    assert "Cannot connect to library: TimeoutError" in ours
    for private in ("CARD1", "SECRET-PIN"):
        assert private not in ours
