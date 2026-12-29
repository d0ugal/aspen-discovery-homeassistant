"""Actions for the Aspen Discovery integration."""

from __future__ import annotations

from dataclasses import asdict
from typing import cast

import probatio
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.service import async_get_config_entry
from homeassistant.util.json import JsonValueType

from .api import AspenDiscoveryConnectionError
from .const import DOMAIN
from .coordinator import AspenDiscoveryConfigEntry

SERVICE_RENEW_ALL = "renew_all"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Add the actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_RENEW_ALL,
        _async_renew_all,
        schema=probatio.Schema({probatio.Optional(ATTR_CONFIG_ENTRY_ID): str}),
        supports_response=SupportsResponse.OPTIONAL,
    )


async def _async_renew_all(call: ServiceCall) -> ServiceResponse:
    """Renew for one account or all of them, returning each one's result by entry ID."""
    entries: list[AspenDiscoveryConfigEntry]
    if entry_id := call.data.get(ATTR_CONFIG_ENTRY_ID):
        entries = [async_get_config_entry(call.hass, DOMAIN, entry_id)]
    else:
        entries = call.hass.config_entries.async_loaded_entries(DOMAIN)

    results: dict[str, JsonValueType] = {}
    errors = []
    for entry in entries:
        try:
            result = await entry.runtime_data.client.renew_all()
        except AspenDiscoveryConnectionError as err:
            errors.append(str(err))
        else:
            results[entry.entry_id] = cast(JsonValueType, asdict(result))
            await entry.runtime_data.async_request_refresh()

    # Only after trying every account, so one failure does not stop the others.
    if errors:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="renew_failed",
            translation_placeholders={
                "failed": str(len(errors)),
                "total": str(len(entries)),
                "errors": ", ".join(sorted(set(errors))),
            },
        )
    return {"accounts": results}
