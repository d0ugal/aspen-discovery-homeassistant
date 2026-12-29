"""Unit tests for the renew service."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.aspen_discovery.api import AspenDiscoveryForbiddenError
from custom_components.aspen_discovery.const import DOMAIN
from custom_components.aspen_discovery.services import _renew_all

RENEWED = {"success": True, "messages": ["1 of 1 titles were renewed"]}


def _account(**renew):
    return SimpleNamespace(
        client=SimpleNamespace(renew_all=AsyncMock(**renew)), async_request_refresh=AsyncMock()
    )


def _call(accounts, entry_id=None):
    return asyncio.run(_renew_all(SimpleNamespace(data={DOMAIN: accounts}), entry_id))


def test_renews_every_account_and_refreshes():
    accounts = {"one": _account(return_value=RENEWED), "two": _account(return_value=RENEWED)}

    assert _call(accounts) == {"accounts": {"one": RENEWED, "two": RENEWED}}
    for account in accounts.values():
        account.async_request_refresh.assert_awaited_once()


def test_renews_one_account():
    accounts = {"one": _account(return_value=RENEWED), "two": _account(return_value=RENEWED)}

    assert _call(accounts, "two") == {"accounts": {"two": RENEWED}}
    accounts["one"].client.renew_all.assert_not_awaited()


def test_a_failure_is_reported_after_trying_the_other_accounts():
    accounts = {
        "one": _account(side_effect=AspenDiscoveryForbiddenError("HTTP 403")),
        "two": _account(return_value=RENEWED),
    }

    with pytest.raises(HomeAssistantError, match="1 of 2 library accounts: HTTP 403"):
        _call(accounts)
    accounts["two"].async_request_refresh.assert_awaited_once()


def test_unknown_account():
    with pytest.raises(ServiceValidationError):
        _call({}, "missing")
