from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any
from urllib.parse import urlparse

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    AspenDiscoveryAuthError,
    AspenDiscoveryBlockedError,
    AspenDiscoveryClient,
    AspenDiscoveryConnectionError,
)
from .const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = timedelta(hours=3)
RETRY_INTERVAL = timedelta(minutes=30)


@dataclass
class AspenDiscoveryData:
    summary: dict[str, Any] = field(default_factory=dict)
    # None when the library would not provide them.
    checkouts: list[dict[str, Any]] | None = None


class AspenDiscoveryCoordinator(DataUpdateCoordinator[AspenDiscoveryData]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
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
            base_url=entry.data[CONF_URL],
            username=entry.data[CONF_USERNAME],
            password=entry.data[CONF_PASSWORD],
        )

    async def _async_update_data(self) -> AspenDiscoveryData:
        try:
            data = await self._fetch()
        except AspenDiscoveryAuthError as err:
            raise ConfigEntryAuthFailed("Invalid library card number or PIN") from err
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
            raise UpdateFailed("The library's website is blocking Home Assistant") from err
        except AspenDiscoveryConnectionError as err:
            self.update_interval = RETRY_INTERVAL
            raise UpdateFailed(f"Cannot connect to library: {err}") from err

        self.update_interval = UPDATE_INTERVAL
        self.async_clear_issue()
        return data

    async def _fetch(self) -> AspenDiscoveryData:
        # Re-login on every update — session expires after ~24 min inactivity
        # and we poll less often, so maintaining state across polls isn't worthwhile.
        await self.client.login()
        return AspenDiscoveryData(
            summary=await self.client.get_ils_summary(),
            checkouts=await self.client.get_checkouts(),
        )

    def async_clear_issue(self) -> None:
        ir.async_delete_issue(self.hass, DOMAIN, self._issue_id)
