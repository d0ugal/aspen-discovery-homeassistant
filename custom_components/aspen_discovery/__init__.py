"""The Aspen Discovery integration."""

from __future__ import annotations

from datetime import datetime

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .coordinator import AspenDiscoveryConfigEntry, AspenDiscoveryCoordinator
from .services import async_setup_services

PLATFORMS = [Platform.CALENDAR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Add the actions, which exist whether or not an account is loaded."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AspenDiscoveryConfigEntry) -> bool:
    """Set up one library account."""
    coordinator = AspenDiscoveryCoordinator(hass, entry)
    # Set up even if this fails: the entities show as unavailable until the
    # coordinator's next attempt, rather than Home Assistant retrying the whole
    # setup, and so the login, every few minutes for as long as the library is down.
    await coordinator.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # The time left, and where overdue items appear, depend on today's date.
    @callback
    def _date_changed(_now: datetime) -> None:
        coordinator.async_update_listeners()

    entry.async_on_unload(async_track_time_change(hass, _date_changed, hour=0, minute=0, second=0))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AspenDiscoveryConfigEntry) -> bool:
    """Unload one library account."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        entry.runtime_data.async_clear_issue()
    return unloaded
