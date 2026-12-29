"""Tests for the due dates calendar."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import Library

CALENDAR = "calendar.library_due_dates"
PAGE = """
<div class="result row">
  <div><span class="result-title notranslate">Private Book</span></div>
  <div class="row">
    <div class="result-label">Due</div><div class="result-value">Jan  4, 2027</div>
  </div>
</div>"""


async def _events(hass: HomeAssistant) -> list[tuple[str, str]]:
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": CALENDAR,
            "start_date_time": "2026-12-29 00:00:00",
            "end_date_time": "2027-02-01 00:00:00",
        },
        blocking=True,
        return_response=True,
    )
    return [(e["summary"], e["start"]) for e in response[CALENDAR]["events"]]


async def test_due_dates_are_local_and_overdue_items_are_today(
    hass: HomeAssistant, setup, entry: MockConfigEntry
) -> None:
    await setup(entry)

    assert await _events(hass) == [
        ("Private Book One", "2027-01-04"),
        ("Private Book Two", "2027-01-05"),
        ("Private Overdue Book", "2026-12-29"),
    ]
    assert hass.states.get(CALENDAR).attributes["message"] == "Private Overdue Book"


@pytest.mark.parametrize("failure", [{"status": 403}, {"json": {"result": {"success": False}}}])
async def test_falls_back_to_the_web_page(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry, failure: dict
) -> None:
    library.respond("getPatronCheckedOutItems", **failure)
    library.respond("getCheckouts", json={"success": True, "checkouts": PAGE})

    await setup(entry)

    assert await _events(hass) == [("Private Book", "2027-01-04")]


async def test_nothing_borrowed(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    library.respond(
        "getPatronCheckedOutItems", json={"result": {"success": True, "checkedOutItems": []}}
    )

    await setup(entry)

    assert hass.states.get(CALENDAR).state == "off"
    assert await _events(hass) == []
