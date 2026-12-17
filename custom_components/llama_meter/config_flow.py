"""Config flow for the Llama Meter integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from aiohttp import ClientError, ClientTimeout

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import homeassistant.helpers.config_validation as cv

from .const import (
    CONF_HOST,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST, default=DEFAULT_HOST): cv.string,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=65535)
        ),
        vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=10, max=86400)
        ),
    }
)


async def async_test_connection(
    hass: HomeAssistant, host: str, port: int
) -> bool:
    """Return True when GET http://host:port/metrics answers HTTP 200."""
    url = f"http://{host}:{port}/metrics"
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            url, timeout=ClientTimeout(total=REQUEST_TIMEOUT)
        ) as resp:
            return resp.status == 200
    except (ClientError, OSError) as err:
        _LOGGER.debug("Test de connexion à %s échoué: %s", url, err)
        return False


class LlamaMeterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the Llama Meter config flow."""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> LlamaMeterOptionsFlow:
        """Get the options flow (modify host/port/scan_interval).

        Synchronous on purpose: Home Assistant calls this without awaiting
        it and uses the returned instance directly as the flow handler
        (an ``async def`` here would return a coroutine -> HTTP 500).
        """
        return LlamaMeterOptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the user step: host/port/scan_interval form."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input[CONF_PORT])
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])
            unique_id = f"{host}:{port}"

            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            if await async_test_connection(self.hass, host, port):
                return self.async_create_entry(
                    title=f"Llama Meter {unique_id}",
                    data={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                )

            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=USER_SCHEMA,
            errors=errors,
        )


class LlamaMeterOptionsFlow(OptionsFlow):
    """Handle options: allow changing host/port/scan_interval."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize the options flow with its config entry.

        The entry is kept on the instance (``_config_entry``) rather than
        relying on an attribute Home Assistant may or may not set.
        """
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input[CONF_PORT])
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])

            # Test the connection before saving. The update listener in
            # __init__.py reloads the integration automatically.
            if await async_test_connection(self.hass, host, port):
                self.hass.config_entries.async_update_entry(
                    self._config_entry,
                    data={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                )
                return self.async_create_entry(title="", data={})

            errors["base"] = "cannot_connect"

        # Pre-fill with current values.
        current_data = self._config_entry.data
        default_schema = vol.Schema(
            {
                vol.Required(
                    CONF_HOST, default=current_data.get(CONF_HOST, DEFAULT_HOST)
                ): cv.string,
                vol.Required(
                    CONF_PORT, default=current_data.get(CONF_PORT, DEFAULT_PORT)
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=current_data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=10, max=86400)),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=default_schema,
            errors=errors,
        )
