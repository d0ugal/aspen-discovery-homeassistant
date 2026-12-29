"""Data coordinator for the Aspen Discovery integration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from urllib.parse import urlparse

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    AspenDiscoveryAuthError,
    AspenDiscoveryBlockedError,
    AspenDiscoveryClient,
    AspenDiscoveryConnectionError,
    Checkout,
)
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = timedelta(hours=3)
RETRY_INTERVAL = timedelta(minutes=30)

type AspenDiscoveryConfigEntry = ConfigEntry[AspenDiscoveryCoordinator]


@dataclass(frozen=True, slots=True)
class AspenDiscoveryData:
    """The state of an account."""

    summary: dict[str, Any]
    # None when the library would not provide them.
    checkouts: list[Checkout] | None


class AspenDiscoveryCoordinator(DataUpdateCoordinator[AspenDiscoveryData]):
    """Fetches one account."""

    config_entry: AspenDiscoveryConfigEntry

    def __init__(self, hass: HomeAssistant, entry: AspenDiscoveryConfigEntry) -> None:
        """Set up the client for the account."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            config_entry=entry,
        )
        self._issue_id = f"library_blocked_{entry.entry_id}"
        self._library = urlparse(entry.data[CONF_URL]).netloc
        self.client = AspenDiscoveryClient(
            # A session of its own, because its cookies hold the login.
            async_create_clientsession(hass),
            entry.data[CONF_URL],
            entry.data[CONF_USERNAME],
            entry.data[CONF_PASSWORD],
        )

    async def _async_update_data(self) -> AspenDiscoveryData:
        try:
            data = await self._fetch()
        except AspenDiscoveryAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except AspenDiscoveryBlockedError as err:
            # Not worth retrying early: only the library can lift the block.
            self.update_interval = UPDATE_INTERVAL
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self._issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="library_blocked",
                translation_placeholders={"library": self._library},
            )
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="library_blocked"
            ) from err
        except AspenDiscoveryConnectionError as err:
            self.update_interval = RETRY_INTERVAL
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err

        self.update_interval = UPDATE_INTERVAL
        self.async_clear_issue()
        return data

    async def _fetch(self) -> AspenDiscoveryData:
        # Log in on every update. The session expires after about 24 minutes, and
        # updates are further apart than that.
        await self.client.login()
        return AspenDiscoveryData(
            summary=await self.client.get_ils_summary(),
            checkouts=await self.client.get_checkouts(),
        )

    @callback
    def async_clear_issue(self) -> None:
        """Remove the message about the library blocking Home Assistant."""
        ir.async_delete_issue(self.hass, DOMAIN, self._issue_id)
