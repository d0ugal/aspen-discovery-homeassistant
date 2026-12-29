"""Tests for the config flow."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.aspen_discovery.const import DOMAIN

from .conftest import BLOCKED, URL, Library

ACCOUNT = {"url": "catalogue.example.org/", "username": "CARD 1", "password": "SECRET-PIN"}
FAILURES = [
    ({"json": {"result": {"success": False}}}, "invalid_auth"),
    (BLOCKED, "library_blocked"),
    ({"status": 500}, "cannot_connect"),
    ({"exc": TimeoutError()}, "cannot_connect"),
    ({"text": "<html>"}, "cannot_connect"),
    ({"exc": RuntimeError()}, "unknown"),
]


async def _start(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}
    return result


async def test_adding_an_account(hass: HomeAssistant, library: Library) -> None:
    result = await _start(hass)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT)
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"url": URL, "username": "CARD1", "password": "SECRET-PIN"}
    assert result["result"].unique_id == "catalogue.example.org_CARD1"


@pytest.mark.parametrize(("response", "error"), FAILURES)
async def test_login_problems_are_explained_and_can_be_corrected(
    hass: HomeAssistant, library: Library, response: dict, error: str
) -> None:
    library.respond("loginUser", **response)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    library.restore()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_an_account_can_only_be_added_once(
    hass: HomeAssistant, library: Library, entry: MockConfigEntry
) -> None:
    entry.add_to_hass(hass)
    result = await _start(hass)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_signing_in_again(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    await setup(entry)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"

    library.respond("loginUser", json={"result": {"success": False}})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"password": "wrong"}
    )
    assert result["errors"] == {"base": "invalid_auth"}
    assert entry.data["password"] == "SECRET-PIN"

    library.restore()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"password": "new"})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data["password"] == "new"
