from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import AspenDiscoveryCoordinator
from .services import SERVICE_RENEW_ALL, async_register_services

PLATFORMS = ["sensor", "calendar"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = AspenDiscoveryCoordinator(hass, entry)
    # Set up even if this fails: the entities show as unavailable until the
    # coordinator's next attempt, rather than Home Assistant retrying the whole
    # setup, and so the login, every few minutes for as long as the library is down.
    await coordinator.async_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async_register_services(hass)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        coordinator: AspenDiscoveryCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        coordinator.async_clear_issue()
        await coordinator.client.close()

        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, SERVICE_RENEW_ALL)

    return unload_ok
