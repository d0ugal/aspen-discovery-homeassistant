"""Unit tests for the config flow."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

from custom_components.aspen_discovery.api import (
    AspenDiscoveryAuthError,
    AspenDiscoveryBlockedError,
    AspenDiscoveryConnectionError,
)
from custom_components.aspen_discovery.config_flow import AspenDiscoveryConfigFlow

LOGIN = "custom_components.aspen_discovery.config_flow.AspenDiscoveryClient.login"
ACCOUNT = {"url": "https://catalogue.example.org", "username": "1234", "password": "old"}


def _flow():
    flow = AspenDiscoveryConfigFlow()
    flow.entry = SimpleNamespace(data=ACCOUNT, title="Library")
    flow._get_reauth_entry = lambda: flow.entry
    flow.async_show_form = Mock()
    flow.async_create_entry = Mock()
    flow.async_update_reload_and_abort = Mock()
    flow.async_set_unique_id = AsyncMock()
    flow._abort_if_unique_id_configured = Mock()
    return flow


@pytest.mark.parametrize(
    ("raised", "error"),
    [
        (AspenDiscoveryAuthError, "invalid_auth"),
        (AspenDiscoveryBlockedError, "library_blocked"),
        (AspenDiscoveryConnectionError, "cannot_connect"),
    ],
)
def test_setup_explains_login_failures(raised, error):
    flow = _flow()
    with patch(LOGIN, AsyncMock(side_effect=raised)):
        asyncio.run(flow.async_step_user(dict(ACCOUNT)))

    assert flow.async_show_form.call_args.kwargs["errors"] == {"base": error}
    flow.async_create_entry.assert_not_called()


def test_setup_creates_an_entry():
    flow = _flow()
    with patch(LOGIN, AsyncMock(return_value="Reader")):
        asyncio.run(flow.async_step_user(dict(ACCOUNT)))

    assert flow.async_create_entry.call_args.kwargs["data"] == ACCOUNT


def test_reauth_saves_the_new_pin():
    flow = _flow()
    with patch(LOGIN, AsyncMock(return_value="Reader")):
        asyncio.run(flow.async_step_reauth_confirm({"password": "new"}))

    flow.async_update_reload_and_abort.assert_called_once_with(
        flow.entry, data_updates={"password": "new"}
    )


def test_reauth_keeps_the_old_pin_if_the_new_one_fails():
    flow = _flow()
    with patch(LOGIN, AsyncMock(side_effect=AspenDiscoveryAuthError)):
        asyncio.run(flow.async_step_reauth_confirm({"password": "wrong"}))

    flow.async_update_reload_and_abort.assert_not_called()
    assert flow.async_show_form.call_args.kwargs["errors"] == {"base": "invalid_auth"}
