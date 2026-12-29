"""Config flow for the Aspen Discovery integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

import probatio
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import (
    AspenDiscoveryAuthError,
    AspenDiscoveryBlockedError,
    AspenDiscoveryClient,
    AspenDiscoveryConnectionError,
)
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_URL): str,
        probatio.Required(CONF_USERNAME): str,
        probatio.Required(CONF_PASSWORD): str,
    }
)


def _normalise_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return url.rstrip("/")


async def _try_login(
    hass: HomeAssistant, url: str, username: str, password: str
) -> tuple[str, str | None]:
    """Return the patron's name, and an error key if the login failed."""
    session = async_create_clientsession(hass, auto_cleanup=False)
    try:
        client = AspenDiscoveryClient(session, url, username, password)
        return await client.login(), None
    except AspenDiscoveryAuthError:
        return "", "invalid_auth"
    except AspenDiscoveryBlockedError:
        return "", "library_blocked"
    except AspenDiscoveryConnectionError:
        return "", "cannot_connect"
    except Exception:
        _LOGGER.exception("Unexpected error during login")
        return "", "unknown"
    finally:
        session.detach()


class AspenDiscoveryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Signs in to a library account."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the library and the account."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = _normalise_url(user_input[CONF_URL])
            username = user_input[CONF_USERNAME].strip().replace(" ", "")
            password = user_input[CONF_PASSWORD]

            patron_name, error = await _try_login(self.hass, url, username, password)
            if error:
                errors["base"] = error
            else:
                host = urlparse(url).netloc
                await self.async_set_unique_id(f"{host}_{username}")
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=f"{patron_name} @ {host}",
                    data={
                        CONF_URL: url,
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Start again after the library rejects the saved PIN."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the new PIN."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()

        if user_input is not None:
            password = user_input[CONF_PASSWORD]
            _, error = await _try_login(
                self.hass, entry.data[CONF_URL], entry.data[CONF_USERNAME], password
            )
            if not error:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: password}
                )
            errors["base"] = error

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=probatio.Schema({probatio.Required(CONF_PASSWORD): str}),
            description_placeholders={"account": entry.title},
            errors=errors,
        )
