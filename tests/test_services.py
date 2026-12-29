"""Tests for the renew action."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.aspen_discovery.const import DOMAIN

from .conftest import Library, make_entry

RENEWED = {"success": True, "messages": ["2 of 3 titles were renewed"]}


async def _renew(hass: HomeAssistant, **data):
    return await hass.services.async_call(
        DOMAIN, "renew_all", data, blocking=True, return_response=True
    )


async def test_renews_every_account_and_updates_them(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    await setup(entry)
    await setup(make_entry(2, "Other"))
    logins = len(library.requests("loginUser"))

    assert await _renew(hass) == {"accounts": {"entry1": RENEWED, "entry2": RENEWED}}

    assert [r["username"] for r in library.requests("renewAll")] == ["CARD1", "CARD2"]
    assert len(library.requests("loginUser")) == logins + 2


async def test_renews_one_account(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    await setup(entry)
    await setup(make_entry(2, "Other"))

    assert await _renew(hass, config_entry_id="entry2") == {"accounts": {"entry2": RENEWED}}

    assert [r["username"] for r in library.requests("renewAll")] == ["CARD2"]


async def test_a_fee_that_needs_confirming_is_not_a_failure(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    await setup(entry)
    library.respond(
        "renewAll",
        json={"result": {"success": False, "confirmRenewalFee": True, "message": "There is a fee"}},
    )

    assert await _renew(hass) == {
        "accounts": {"entry1": {"success": False, "messages": ["There is a fee"]}}
    }


@pytest.mark.parametrize(
    "response", [{"status": 403}, {"json": {"result": {"success": False, "message": "No"}}}]
)
async def test_a_failure_is_reported_after_trying_every_account(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry, response: dict
) -> None:
    await setup(entry)
    await setup(make_entry(2, "Other"))
    library.respond("renewAll", **response)

    with pytest.raises(HomeAssistantError, match="2 of 2 library accounts"):
        await _renew(hass)

    assert len(library.requests("renewAll")) == 2


async def test_an_account_that_is_not_loaded(
    hass: HomeAssistant, setup, entry: MockConfigEntry
) -> None:
    await setup(entry)
    await hass.config_entries.async_unload(entry.entry_id)

    for entry_id in (entry.entry_id, "missing"):
        with pytest.raises(ServiceValidationError):
            await _renew(hass, config_entry_id=entry_id)
