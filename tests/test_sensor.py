"""Tests for the next due date."""

from __future__ import annotations

import json

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from .conftest import Library

SENSOR = "sensor.library_next_due_date"


def _checkouts(*due: int) -> dict:
    items = [{"title": f"Private {n}", "dueDate": when} for n, when in enumerate(due)]
    return {"json": {"result": {"success": True, "checkedOutItems": items}}}


async def test_next_due_date_counts_items_without_naming_them(
    hass: HomeAssistant,
    setup,
    library: Library,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    # Two on 4 January and one on 5 January, in New York.
    library.respond("getPatronCheckedOutItems", **_checkouts(1799125140, 1799125140, 1799125200))
    await setup(entry)

    state = hass.states.get(SENSOR)
    assert state.state == "2027-01-04"
    assert state.attributes["items"] == 2
    assert state.attributes["days_until"] == 6
    assert "Private" not in json.dumps(state.as_dict(), default=str)

    # Counts down at local midnight.
    freezer.move_to("2026-12-30 05:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(SENSOR).attributes["days_until"] == 5


async def test_overdue_items_come_first(hass: HomeAssistant, setup, entry: MockConfigEntry) -> None:
    await setup(entry)

    state = hass.states.get(SENSOR)
    assert state.state == "2026-12-22"
    assert state.attributes["days_until"] == -7


async def test_nothing_borrowed(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    library.respond("getPatronCheckedOutItems", **_checkouts())

    await setup(entry)

    assert hass.states.get(SENSOR).state == "unknown"
