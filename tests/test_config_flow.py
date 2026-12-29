"""Tests for the config flow."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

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


@pytest.mark.parametrize(
    ("name", "title"),
    [({}, "Library"), ({"name": "Bookworm "}, "Bookworm"), ({"name": " "}, "Library")],
)
async def test_adding_an_account(
    hass: HomeAssistant, library: Library, name: dict, title: str
) -> None:
    result = await _start(hass)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT | name)
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    # Never named after the patron, whose name would end up in entity IDs.
    assert result["title"] == title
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


async def test_the_library_moves_its_catalogue(
    hass: HomeAssistant,
    setup,
    library: Library,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    await setup(entry)
    new = "https://new.example.org"

    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    aioclient_mock.post(f"{new}/AJAX/JSON", json={"result": {"success": False}})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"url": new, "password": "wrong"}
    )
    assert result["errors"] == {"base": "invalid_auth"}
    assert entry.data["url"] == URL

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{new}/AJAX/JSON", json={"result": {"success": True}})
    aioclient_mock.get(f"{new}/MyAccount/AJAX", status=500)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"url": new, "password": "new"}
    )
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == "new.example.org_CARD1"
    assert entry.data == {"url": new, "username": "CARD1", "password": "new"}
    assert entry.title == "Library"


async def test_changing_only_the_pin(
    hass: HomeAssistant, setup, library: Library, entry: MockConfigEntry
) -> None:
    await setup(entry)
    result = await entry.start_reconfigure_flow(hass)

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"url": URL, "password": "new"}
    )
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    assert entry.data["password"] == "new"
