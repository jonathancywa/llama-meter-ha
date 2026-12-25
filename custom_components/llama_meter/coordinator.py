"""Data update coordinator for the Llama Meter integration.

Fetches the llama-tokmeter OpenMetrics (Prometheus text) endpoint and
parses the metric sample lines into a dict of the known metrics. Both
prefixes are accepted: ``ai:`` (meter v6, multi-backend) and the legacy
``llamacpp:`` (meter <= v5). A metric that is absent (or unparsable) is
reported as None, which translates into an "unavailable" entity in
Home Assistant.

Since meter v7.5 the payload also carries caller-attribution info
metrics (``caller_info`` / ``caller_recent_info``), parsed into a dict /
list instead of a float (see parse_metrics).
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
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
    FX_PROVIDERS,
    FX_REFRESH_INTERVAL,
    METRIC_CALLER_INFO,
    METRIC_CALLER_RECENT_INFO,
    METRIC_EUR_CHF_RATE,
    METRIC_MONEY_SAVED,
    METRIC_MONEY_SAVED_CHF,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)

# Matches an OpenMetrics sample line, e.g.:
#   ai:money_saved_eur_total 1.234          (meter v6+)
#   ai:tokmeter_version{version="7.1.0"} 1  (info metric with label)
#   llamacpp:tokmeter_up{job="x"} 1         (legacy, meter <= v5)
# Optional labels {...} and a trailing timestamp/exemplar are tolerated.
METRIC_LINE_RE = re.compile(
    r"^(?:ai|llamacpp):([A-Za-z0-9_]+)(?:\{([^}]*)\})?[ \t]+(\S+)"
)

# Extracts a label value from the {...} block, e.g. version="7.1.0" -> 7.1.0.
# Escaped quotes/backslashes inside values are tolerated (Prometheus escapes
# them as \" and \\).
LABEL_RE = re.compile(r'(\w+)="((?:[^"\\]|\\.)*)"')


def _unescape_label(value: str) -> str:
    """Reverse the meter's label escaping, left to right.

    Mirrors meter.py _prom_esc: \\" -> ", \\ -> \\, \n -> newline.
    A single pass so a doubled backslash is not double-unescaped.
    """
    out: list[str] = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            nxt = value[i + 1]
            if nxt == '"':
                out.append('"')
            elif nxt == "\\":
                out.append("\\")
            elif nxt == "n":
                out.append("\n")
            else:
                out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)

# Value returned by the tokmeter when the GPU has not reached
# break-even yet ("pas encore rentable").
NOT_PROFITABLE = -1.0


def parse_metrics(text: str) -> dict[str, Any]:
    """Parse OpenMetrics text and return the llama-tokmeter values.

    Every key of ALL_METRICS is always present; the value is None when
    the metric is missing from the payload or cannot be parsed. The
    tokmeter_version metric is stored as a string (the version label).

    Since meter v7.5, caller attribution is stored as structured data
    instead of floats:

    - ``caller_info``: dict {caller, detail, model} for the in-flight
      request, or None (the series is absent when the engine is idle);
    - ``caller_recent_info``: list of dicts {caller, detail, model}
      ordered by their ``index`` label (0 = most recent, up to 10).
    """
    data: dict[str, Any] = {metric: None for metric in ALL_METRICS}
    recent_calls: list[tuple[int, dict[str, str]]] = []

    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue  # comment / HELP / TYPE / EOF
        match = METRIC_LINE_RE.match(line)
        if match is None:
            continue
        name = match.group(1)
        labels_str = match.group(2) or ""
        raw_value = match.group(3)
        if name not in data:
            continue
        # Info metric: ai:tokmeter_version{version="7.1.0"} 1 -> store the label.
        if name == "tokmeter_version":
            label_match = LABEL_RE.search(labels_str)
            if label_match and label_match.group(1) == "version":
                data[name] = label_match.group(2)
            continue
        # v7.5 caller attribution (info metrics, value always 1).
        if name == METRIC_CALLER_INFO:
            labels = {
                k: _unescape_label(v) for k, v in LABEL_RE.findall(labels_str)
            }
            caller = labels.get("caller")
            if caller:
                data[name] = {
                    "caller": caller,
                    "detail": labels.get("detail", ""),
                    "model": labels.get("model", ""),
                }
            continue
        if name == METRIC_CALLER_RECENT_INFO:
            labels = {
                k: _unescape_label(v) for k, v in LABEL_RE.findall(labels_str)
            }
            caller = labels.get("caller")
            if not caller:
                continue
            try:
                index = int(labels.get("index", "-1"))
            except ValueError:
                index = -1
            recent_calls.append((index, {
                "caller": caller,
                "detail": labels.get("detail", ""),
                "model": labels.get("model", ""),
            }))
            continue
        try:
            data[name] = float(raw_value)
        except ValueError:
            _LOGGER.debug("Valeur invalide pour %s: %r", name, raw_value)

    # Order the recent callers by their index label (0 = most recent).
    if recent_calls:
        recent_calls.sort(key=lambda item: item[0])
        data[METRIC_CALLER_RECENT_INFO] = [entry for _, entry in recent_calls]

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

        # EUR -> CHF exchange rate state (in-memory cache).
        self._eur_chf_rate: float | None = None
        self._fx_last_success: datetime | None = None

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

        # Exchange rate: refresh when missing or older than FX_REFRESH_INTERVAL.
        await self._async_refresh_fx_rate()
        data[METRIC_EUR_CHF_RATE] = self._eur_chf_rate
        money_eur = data.get(METRIC_MONEY_SAVED)
        if money_eur is not None and self._eur_chf_rate is not None:
            data[METRIC_MONEY_SAVED_CHF] = money_eur * self._eur_chf_rate
        else:
            data[METRIC_MONEY_SAVED_CHF] = None

        _LOGGER.debug("Métriques llama-tokmeter récupérées: %s", data)
        return data

    async def _async_refresh_fx_rate(self) -> None:
        """Refresh the EUR->CHF rate at most every FX_REFRESH_INTERVAL.

        Free APIs are tried in order; on success the previous rate is
        replaced. On failure the previous rate (if any) is kept and the
        next coordinator update will retry.
        """
        now = datetime.now(timezone.utc)
        if (
            self._eur_chf_rate is not None
            and self._fx_last_success is not None
            and (now - self._fx_last_success).total_seconds()
            < FX_REFRESH_INTERVAL
        ):
            return  # rate is fresh enough

        session = async_get_clientsession(self.hass)
        for url in FX_PROVIDERS:
            try:
                async with session.get(
                    url, timeout=ClientTimeout(total=REQUEST_TIMEOUT)
                ) as resp:
                    if resp.status != 200:
                        _LOGGER.warning(
                            "Taux EUR/CHF: réponse HTTP %s via %s",
                            resp.status,
                            url,
                        )
                        continue
                    payload = await resp.json(content_type=None)
                rate = payload.get("rates", {}).get("CHF")
                if rate is None:
                    _LOGGER.warning("Taux EUR/CHF absent dans %s", url)
                    continue
                self._eur_chf_rate = float(rate)
                self._fx_last_success = now
                _LOGGER.debug(
                    "Taux de change EUR/CHF mis à jour: %s", self._eur_chf_rate
                )
                return
            except (ClientError, OSError, ValueError) as err:
                _LOGGER.warning(
                    "Taux EUR/CHF indisponible via %s: %s", url, err
                )
                continue

        if self._eur_chf_rate is None:
            _LOGGER.info(
                "Aucun taux EUR/CHF disponible; nouvel essai à la "
                "prochaine mise à jour."
            )
        else:
            _LOGGER.info(
                "Conservation du dernier taux EUR/CHF connu (%s); "
                "nouvel essai à la prochaine mise à jour.",
                self._eur_chf_rate,
            )
