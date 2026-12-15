"""Config flow for the Llama Meter integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from aiohttp import ClientError, ClientTimeout

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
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
