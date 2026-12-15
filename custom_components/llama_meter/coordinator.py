"""Data update coordinator for the Llama Meter integration.

Fetches the llama-tokmeter OpenMetrics (Prometheus text) endpoint and
parses the ``llamacpp:`` sample lines into a dict of the 7 known
metrics. A metric that is absent (or unparsable) is reported as None,
which translates into an "unavailable" entity in Home Assistant.
"""

from __future__ import annotations

import logging
import re
from datetime import timedelta
from typing import Any

from aiohttp import ClientError, ClientTimeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import (
    ALL_METRICS,
    CONF_HOST,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)

# Matches an OpenMetrics sample line, e.g.:
#   llamacpp:money_saved_eur_total 1.234
#   llamacpp:tokmeter_up{job="x"} 1
# Optional labels {...} and a trailing timestamp/exemplar are tolerated.
METRIC_LINE_RE = re.compile(
    r"^llamacpp:([A-Za-z0-9_]+)(?:\{[^}]*\})?[ \t]+(\S+)"
)

# Value returned by the tokmeter when the GPU has not reached
# break-even yet ("pas encore rentable").
NOT_PROFITABLE = -1.0


def parse_metrics(text: str) -> dict[str, float | None]:
    """Parse OpenMetrics text and return the 7 llama-tokmeter values.

    Every key of ALL_METRICS is always present; the value is None when
    the metric is missing from the payload or cannot be parsed.
    """
    data: dict[str, float | None] = {metric: None for metric in ALL_METRICS}

    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue  # comment / HELP / TYPE / EOF
        match = METRIC_LINE_RE.match(line)
        if match is None:
            continue
        name, raw_value = match.group(1), match.group(2)
        if name not in data:
            continue
        try:
            data[name] = float(raw_value)
        except ValueError:
            _LOGGER.debug("Valeur invalide pour %s: %r", name, raw_value)

    return data


class LlamaMeterCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator polling the llama-tokmeter metrics endpoint."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        self.host: str = entry.data[CONF_HOST]
        self.port: int = int(entry.data[CONF_PORT])
        scan_interval: int = int(
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )

    @property
    def url(self) -> str:
        """Return the metrics endpoint URL."""
        return f"http://{self.host}:{self.port}/metrics"

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch and parse the metrics endpoint."""
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                self.url, timeout=ClientTimeout(total=REQUEST_TIMEOUT)
            ) as resp:
                if resp.status != 200:
                    raise UpdateFailed(
                        f"Réponse inattendue du serveur: HTTP {resp.status}"
                    )
                text = await resp.text()
        except (ClientError, OSError) as err:
            raise UpdateFailed(
                f"Impossible de joindre {self.url}: {err}"
            ) from err

        data = parse_metrics(text)
        _LOGGER.debug("Métriques llama-tokmeter récupérées: %s", data)
        return data
