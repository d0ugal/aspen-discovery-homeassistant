"""Diagnostics for the Aspen Discovery integration.

These get attached to public bug reports. Only add values that do not identify
the user, their library or what they borrow.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import DOMAIN
from .coordinator import AspenDiscoveryCoordinator


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    coordinator: AspenDiscoveryCoordinator = hass.data[DOMAIN][entry.entry_id]
    err = coordinator.last_exception
    data = coordinator.data
    return {
        "last_update_success": coordinator.last_update_success,
        # Only the integration's own wording is known to be free of personal details.
        "last_error": str(err) if isinstance(err, UpdateFailed) else err and type(err).__name__,
        "update_interval": str(coordinator.update_interval),
        "summary_fields": sorted(data.summary) if data else [],
        "checkouts": len(data.checkouts) if data and data.checkouts is not None else None,
    }
