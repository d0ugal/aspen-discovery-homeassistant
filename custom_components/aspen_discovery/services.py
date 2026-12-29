"""Services for the Aspen Discovery integration."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api import AspenDiscoveryConnectionError
from .const import DOMAIN
from .coordinator import AspenDiscoveryCoordinator

SERVICE_RENEW_ALL = "renew_all"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"


def async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_RENEW_ALL):
        return

    async def renew_all(call: ServiceCall) -> ServiceResponse:
        return await _renew_all(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))

    hass.services.async_register(
        DOMAIN,
        SERVICE_RENEW_ALL,
        renew_all,
        schema=vol.Schema({vol.Optional(ATTR_CONFIG_ENTRY_ID): str}),
        supports_response=SupportsResponse.OPTIONAL,
    )


async def _renew_all(hass: HomeAssistant, entry_id: str | None) -> ServiceResponse:
    """Renew for one account or all of them, returning each one's result by entry ID."""
    coordinators: dict[str, AspenDiscoveryCoordinator] = hass.data.get(DOMAIN, {})
    if entry_id is not None:
        if entry_id not in coordinators:
            raise ServiceValidationError("That library account is not set up or not loaded")
        coordinators = {entry_id: coordinators[entry_id]}

    results = {}
    errors = []
    for account, coordinator in list(coordinators.items()):
        try:
            results[account] = await coordinator.client.renew_all()
        except AspenDiscoveryConnectionError as err:
            errors.append(str(err))
        else:
            await coordinator.async_request_refresh()

    # Only after trying every account, so one failure does not stop the others.
    if errors:
        raise HomeAssistantError(
            f"Could not renew for {len(errors)} of {len(coordinators)} library accounts: "
            + ", ".join(sorted(set(errors)))
        )
    return {"accounts": results}
