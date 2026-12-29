"""Shared fixtures. The tests run inside a real Home Assistant core."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.syrupy import HomeAssistantSnapshotExtension
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from syrupy.assertion import SnapshotAssertion

from custom_components.aspen_discovery.const import DOMAIN

URL = "https://catalogue.example.org"
NOW = "2026-12-29 12:00:00+00:00"

# Where Aspen answers each method, and what it says for an account with three books.
_POST, _GET = "post", "get"
ENDPOINTS = {
    "loginUser": (_POST, "/AJAX/JSON"),
    "getMenuDataIls": (_GET, "/MyAccount/AJAX"),
    "getPatronCheckedOutItems": (_POST, "/API/UserAPI"),
    "getCheckouts": (_GET, "/MyAccount/AJAX"),
    "renewAll": (_POST, "/API/UserAPI"),
}
RESPONSES = {
    "loginUser": {"result": {"success": True, "name": "Private Reader"}},
    "getMenuDataIls": {
        "success": True,
        "summary": {
            "numCheckedOut": 3,
            "numOverdue": 1,
            "numAvailableHolds": 1,
            "numUnavailableHolds": 2,
            "totalFines": 1.5,
        },
    },
    "getPatronCheckedOutItems": {
        "result": {
            "success": True,
            "checkedOutItems": [
                # 2027-01-05 04:59 and 05:00 UTC, either side of midnight in New York.
                {"title": "Private Book One", "author": "Author", "dueDate": 1799125140},
                {"title": "Private Book Two", "author": None, "dueDate": "1799125200"},
                {"title": "Private Overdue Book", "dueDate": 1798000000},
                {"title": "Private Ebook", "dueDate": None},
            ],
        }
    },
    "getCheckouts": {"success": True, "checkouts": "<div></div>"},
    "renewAll": {"result": {"success": True, "renewalMessage": ["2 of 3 titles were renewed"]}},
}
BLOCKED = {"status": 403, "headers": {"cf-mitigated": "challenge"}, "text": "Just a moment..."}


class Library:
    """A library's catalogue. Every method works until told otherwise."""

    def __init__(self, mocker: AiohttpClientMocker) -> None:
        self._mocker = mocker
        self._overrides: dict[str, dict] = {}
        self._register()

    def _register(self) -> None:
        self._mocker.clear_requests()
        for name, (method, path) in ENDPOINTS.items():
            response = self._overrides.get(name, {"json": RESPONSES[name]})
            getattr(self._mocker, method)(f"{URL}{path}?method={name}", **response)

    def respond(self, *methods: str, **response) -> None:
        """Change the response to some methods, or without any, to all of them."""
        for name in methods or ENDPOINTS:
            self._overrides[name] = response
        self._register()

    def restore(self) -> None:
        self._overrides.clear()
        self._register()

    def requests(self, name: str) -> list:
        """The data sent to a method since the responses last changed."""
        return [
            data for _, url, data, _ in self._mocker.mock_calls if url.query.get("method") == name
        ]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from this repository."""


@pytest.fixture(autouse=True)
async def home(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    # Behind UTC, where mixing up time zones gives the wrong day.
    await hass.config.async_update(time_zone="America/New_York")
    freezer.move_to(NOW)


@pytest.fixture
def snapshot(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    return snapshot.use_extension(HomeAssistantSnapshotExtension)


@pytest.fixture
def library(aioclient_mock: AiohttpClientMocker) -> Library:
    return Library(aioclient_mock)


def make_entry(number: int = 1, title: str = "Library") -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        entry_id=f"entry{number}",
        unique_id=f"catalogue.example.org_CARD{number}",
        title=title,
        data={"url": URL, "username": f"CARD{number}", "password": "SECRET-PIN"},
    )


@pytest.fixture
def entry() -> MockConfigEntry:
    return make_entry()


@pytest.fixture
def setup(hass: HomeAssistant, library: Library) -> Callable[[MockConfigEntry], Awaitable[None]]:
    async def _setup(entry: MockConfigEntry) -> None:
        entry.add_to_hass(hass)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    return _setup
