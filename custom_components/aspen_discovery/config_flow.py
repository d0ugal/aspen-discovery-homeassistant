"""Config flow for the Aspen Discovery integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

import probatio
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME, CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import (
    AspenDiscoveryAuthError,
    AspenDiscoveryBlockedError,
    AspenDiscoveryClient,
    AspenDiscoveryConnectionError,
)
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

DEFAULT_NAME = "Library"
EXAMPLE_URL = "https://catalogue.example.org"

_URL = TextSelector(TextSelectorConfig(type=TextSelectorType.URL))
_PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
_USER_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_NAME, default=DEFAULT_NAME): TextSelector(),
        probatio.Required(CONF_URL): _URL,
        probatio.Required(CONF_USERNAME): TextSelector(),
        probatio.Required(CONF_PASSWORD): _PASSWORD,
    }
)
_RECONFIGURE_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_URL): _URL,
        probatio.Required(CONF_PASSWORD): _PASSWORD,
    }
)
_REAUTH_SCHEMA = probatio.Schema({probatio.Required(CONF_PASSWORD): _PASSWORD})


def _unique_id(url: str, username: str) -> str:
    return f"{urlparse(url).netloc}_{username}"


def _normalise_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return url.rstrip("/")


async def _try_login(hass: HomeAssistant, url: str, username: str, password: str) -> str | None:
    """Return an error key if the login fails."""
    session = async_create_clientsession(hass, auto_cleanup=False)
    try:
        await AspenDiscoveryClient(session, url, username, password).login()
    except AspenDiscoveryAuthError:
        return "invalid_auth"
    except AspenDiscoveryBlockedError:
        return "library_blocked"
    except AspenDiscoveryConnectionError:
        return "cannot_connect"
    except Exception:
        _LOGGER.exception("Unexpected error during login")
        return "unknown"
    finally:
        session.detach()
    return None


class AspenDiscoveryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Signs in to a library account."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the library and the account."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = _normalise_url(user_input[CONF_URL])
            username = user_input[CONF_USERNAME].replace(" ", "")
            password = user_input[CONF_PASSWORD]
            await self.async_set_unique_id(_unique_id(url, username))
            self._abort_if_unique_id_configured()
            error = await _try_login(self.hass, url, username, password)
            if error is None:
                return self.async_create_entry(
                    title=user_input[CONF_NAME].strip() or DEFAULT_NAME,
                    data={CONF_URL: url, CONF_USERNAME: username, CONF_PASSWORD: password},
                )
            errors["base"] = error

        return self.async_show_form(
            step_id="user",
            description_placeholders={"example": EXAMPLE_URL},
            data_schema=self.add_suggested_values_to_schema(_USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the PIN, or the address if the library moves its catalogue."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            url = _normalise_url(user_input[CONF_URL])
            password = user_input[CONF_PASSWORD]
            unique_id = _unique_id(url, entry.data[CONF_USERNAME])
            if unique_id != entry.unique_id:
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()
            error = await _try_login(self.hass, url, entry.data[CONF_USERNAME], password)
            if error is None:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=unique_id,
                    data_updates={CONF_URL: url, CONF_PASSWORD: password},
                )
            errors["base"] = error

        return self.async_show_form(
            step_id="reconfigure",
            description_placeholders={"example": EXAMPLE_URL},
            data_schema=self.add_suggested_values_to_schema(
                _RECONFIGURE_SCHEMA, user_input or {CONF_URL: entry.data[CONF_URL]}
            ),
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
            error = await _try_login(
                self.hass, entry.data[CONF_URL], entry.data[CONF_USERNAME], password
            )
            if error is None:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: password}
                )
            errors["base"] = error

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_REAUTH_SCHEMA,
            description_placeholders={"account": entry.title},
            errors=errors,
        )
