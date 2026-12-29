from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .api import (
    AspenDiscoveryAuthError,
    AspenDiscoveryBlockedError,
    AspenDiscoveryClient,
    AspenDiscoveryConnectionError,
)
from .const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): str,
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


def _normalise_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return url.rstrip("/")


async def _try_login(url: str, username: str, password: str) -> tuple[str, str | None]:
    """Return the patron's name, and an error key if the login failed."""
    client = AspenDiscoveryClient(base_url=url, username=username, password=password)
    try:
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
        await client.close()


class AspenDiscoveryConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            url = _normalise_url(user_input[CONF_URL])
            username = user_input[CONF_USERNAME].strip().replace(" ", "")
            password = user_input[CONF_PASSWORD]

            patron_name, error = await _try_login(url, username, password)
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
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the new PIN after the library rejects the saved one."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()

        if user_input is not None:
            password = user_input[CONF_PASSWORD]
            _, error = await _try_login(entry.data[CONF_URL], entry.data[CONF_USERNAME], password)
            if not error:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: password}
                )
            errors["base"] = error

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            description_placeholders={"account": entry.title},
            errors=errors,
        )
