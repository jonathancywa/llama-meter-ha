"""Sensor platform for the Llama Meter integration."""

from __future__ import annotations

import logging

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    METRIC_ALL_TOKENS,
    METRIC_BACKEND,
    METRIC_BACKENDS_COUNT,
    METRIC_BACKENDS_TYPES,
    METRIC_CALLER_INFO,
    METRIC_CALLER_RECENT_INFO,
    METRIC_TOKMETER_VERSION,
    METRIC_AVG_MONEY_3D,
    METRIC_AVG_TOKENS_3D,
    METRIC_CACHE_HIT_RATIO,
    METRIC_CACHE_HIT_RATIO_24H,
    METRIC_DECODE_SPEED,
    METRIC_PROMPT_SPEED,
    METRIC_EUR_CHF_RATE,
    METRIC_INPUT_TOKENS,
    METRIC_MONEY_SAVED,
    METRIC_MONEY_SAVED_CHF,
    METRIC_OUTPUT_TOKENS,
    METRIC_PAYBACK_24H,
    METRIC_PAYBACK_7D,
    METRIC_PAYBACK_3D,
    METRIC_SERVER_STATE,
)
from .coordinator import LlamaMeterCoordinator, NOT_PROFITABLE

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1


def format_compact(value: float) -> str:
    """Format a value for display with an adaptive unit (k / M / Md).

    Below 1000 the value is shown as-is (whole number if whole, else one
    decimal). At or above 1000 it is scaled with one decimal and a
    suffix: k (thousand), M (million), Md (milliard). Examples:
    850 -> "850", 1250 -> "1.2k", 12345 -> "12.3k", 1500000 -> "1.5M".
    """
    magnitude = abs(value)
    if magnitude >= 1_000_000_000:
        scaled, suffix = value / 1_000_000_000, "Md"
    elif magnitude >= 1_000_000:
        scaled, suffix = value / 1_000_000, "M"
    elif magnitude >= 1_000:
        scaled, suffix = value / 1_000, "k"
    else:
        if value == int(value):
            return str(int(value))
        return f"{value:.1f}"
    text = f"{scaled:.1f}"
    if text.endswith(".0"):
        text = text[:-2]
    return f"{text}{suffix}"


class LlamaMeterSensor(CoordinatorEntity, SensorEntity):
    """Base entity for a single llama-tokmeter metric."""

    _attr_should_poll = False

    def __init__(
        self,
        coordinator: LlamaMeterCoordinator,
        entry: ConfigEntry,
        metric: str,
        translation_key: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._metric = metric
        self._attr_translation_key = translation_key
        self._attr_unique_id = f"{entry.entry_id}_{metric}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Llama Meter",
            manufacturer="Llama Meter",
            model="llama-tokmeter",
        )

    @property
    def native_value(self) -> float | None:
        """Return the metric value, or None when missing/unavailable."""
        if self.coordinator.data is None:
            return None
        value = self.coordinator.data.get(self._metric)
        if value is None:
            return None
        if self._is_unavailable_value(value):
            return None
        return value

    def _is_unavailable_value(self, value: float) -> bool:
        """Hook allowing subclasses to flag sentinel values."""
        return False


class MoneySavedSensor(LlamaMeterSensor):
    """Money saved with the local LLM, in euros."""

    _attr_name = "Argent économisé (LLM local)"
    _attr_native_unit_of_measurement = "€"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 3
    _attr_icon = "mdi:currency-eur"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_MONEY_SAVED, "money_saved")


class MoneySavedChfSensor(LlamaMeterSensor):
    """Money saved with the local LLM, in Swiss francs."""

    _attr_name = "Argent économisé (CHF)"
    _attr_native_unit_of_measurement = "CHF"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 3
    # mdi:currency-chf does not exist in the MDI set; use a boxed C instead.
    _attr_icon = "mdi:alpha-c-box"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(
            coordinator, entry, METRIC_MONEY_SAVED_CHF, "money_saved_chf"
        )


class EurChfRateSensor(LlamaMeterSensor):
    """Current EUR -> CHF exchange rate (CHF per 1 EUR)."""

    _attr_name = "Taux EUR/CHF"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 4
    _attr_icon = "mdi:swap-horizontal-circle"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(
            coordinator, entry, METRIC_EUR_CHF_RATE, "eur_chf_rate"
        )


class AllTokensSensor(LlamaMeterSensor):
    """Total number of LLM tokens processed."""

    _attr_name = "Jetons LLM (total)"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_icon = "mdi:counter"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_ALL_TOKENS, "all_tokens")


class InputTokensSensor(LlamaMeterSensor):
    """Number of input (prompt) tokens processed."""

    _attr_name = "Jetons LLM (input)"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_icon = "mdi:arrow-down-bold-circle"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(
            coordinator, entry, METRIC_INPUT_TOKENS, "input_tokens"
        )


class OutputTokensSensor(LlamaMeterSensor):
    """Number of output (generated) tokens processed."""

    _attr_name = "Jetons LLM (output)"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_icon = "mdi:arrow-up-bold-circle"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(
            coordinator, entry, METRIC_OUTPUT_TOKENS, "output_tokens"
        )


class Payback24hSensor(LlamaMeterSensor):
    """GPU payback (break-even) in days, based on the last 24 hours."""

    _attr_name = "Rentabilité GPU (24 h)"
    _attr_native_unit_of_measurement = "j"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:clock-fast"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_PAYBACK_24H, "payback_24h")

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means "not yet profitable" -> report unavailable.
        return value <= NOT_PROFITABLE


class Payback7dSensor(LlamaMeterSensor):
    """GPU payback (break-even) in days, based on the last 7 days."""

    _attr_name = "Rentabilité GPU (7 j)"
    _attr_native_unit_of_measurement = "j"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:clock-fast"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_PAYBACK_7D, "payback_7d")

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means "not yet profitable" -> report unavailable.
        return value <= NOT_PROFITABLE


class Payback3dSensor(LlamaMeterSensor):
    """GPU payback (break-even) in days, based on the last 3 days.

    Requires a meter.py exposing ``gpu_payback_days_3d``; the entity
    stays unavailable until the server reports the metric.
    """

    _attr_name = "Rentabilité GPU (3 j)"
    _attr_native_unit_of_measurement = "j"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:clock-fast"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_PAYBACK_3D, "payback_3d")

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means "not yet profitable" -> report unavailable.
        return value <= NOT_PROFITABLE


class LlamaMeterCompactSensor(CoordinatorEntity, SensorEntity):
    """Human-friendly display of a metric, with an adaptive unit.

    The state is a formatted string (e.g. "12.5k", "1.5M"), meant for
    dashboards; the exact value remains on the original sensor (and in
    its history). No state class and no unit_of_measurement: modern HA
    rejects a non-numeric state ("36.6M") on a sensor that declares a
    unit, which would make the entity fail to load. The formatted string
    is self-contained; the quantity is clear from the sensor name.
    """

    _attr_should_poll = False

    def __init__(
        self,
        coordinator: LlamaMeterCoordinator,
        entry: ConfigEntry,
        metric: str,
        translation_key: str,
        name: str,
        icon: str,
    ) -> None:
        """Initialize the compact display sensor."""
        super().__init__(coordinator)
        self._metric = metric
        self._attr_translation_key = translation_key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{metric}_compact"
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Llama Meter",
            manufacturer="Llama Meter",
            model="llama-tokmeter",
        )

    @property
    def native_value(self) -> str | None:
        """Return the formatted value, or None when unavailable."""
        if self.coordinator.data is None:
            return None
        value = self.coordinator.data.get(self._metric)
        if value is None or value < 0:
            return None
        return format_compact(value)


class ServerStateSensor(LlamaMeterSensor):
    """Live llama.cpp server state, displayed as a readable enum.

    Options: idle / prompt / generating. A -1 from the meter (llama.cpp
    unreachable) is shown as the "unknown" state instead of making the
    entity unavailable, so a dead server stays visible on dashboards
    (deliberate deviation from the -1 -> unavailable pattern used by the
    other sensors, for visibility).
    """

    _attr_name = "État du serveur LLM"
    _attr_device_class = SensorDeviceClass.ENUM
    # "queued" (meter v6, maya backend only): request waiting in queue.
    # "thinking" / "tool" / "reload" (meter v6.1, maya backend only):
    # refined generating states and context reload.
    _attr_options = ["idle", "prompt", "generating", "queued", "thinking",
                     "tool", "reload", "unknown"]
    _attr_icon = "mdi:server"

    # meter value -> enum option (anything unexpected maps to "unknown").
    _STATE_BY_VALUE = {
        0.0: "idle",
        1.0: "prompt",
        2.0: "generating",
        3.0: "queued",
        4.0: "thinking",   # meter v6.1: maya generating, phase "thinking"
        5.0: "tool",       # meter v6.1: maya generating, phase "tools"
        6.0: "reload",     # meter v6.1: maya context reload
    }

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_SERVER_STATE, "server_state")

    @property
    def native_value(self) -> str | None:
        """Return the state option, or None when the metric is missing."""
        if self.coordinator.data is None:
            return None
        value = self.coordinator.data.get(self._metric)
        if value is None:
            return None
        return self._STATE_BY_VALUE.get(value, "unknown")


class BackendSensor(LlamaMeterSensor):
    """Backend detected by llama-tokmeter v6 (llama.cpp or maya).

    Meter value: 0 unknown, 1 llama.cpp, 2 maya. Kept visible as an
    enum (no -1 -> unavailable conversion) like the server state, so a
    meter that cannot detect the backend stays visible on dashboards.
    """

    _attr_name = "Backend LLM"
    _attr_translation_key = "backend"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["unknown", "llamacpp", "maya", "vllm", "xenitium",
                     "strata"]
    _attr_icon = "mdi:memory"

    # meter value -> enum option (anything unexpected maps to "unknown").
    # 3.0 = vllm (meter v7.7, vanilla vLLM), 4.0 = xenitium (meter v7.8),
    # 5.0 = strata (meter v7.9).
    _BACKEND_BY_VALUE = {0.0: "unknown", 1.0: "llamacpp", 2.0: "maya",
                         3.0: "vllm", 4.0: "xenitium", 5.0: "strata"}

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_BACKEND, "backend")

    @property
    def native_value(self) -> str | None:
        """Return the backend option, or None when the metric is missing."""
        if self.coordinator.data is None:
            return None
        value = self.coordinator.data.get(METRIC_BACKEND)
        if value is None:
            return None
        return self._BACKEND_BY_VALUE.get(value, "unknown")


class BackendsMonitoringSensor(LlamaMeterSensor):
    """Backends monitored by llama-tokmeter v7 (multi-source).

    Combines ai:backends_count (number) and ai:backends_types (comma-separated
    string) into a single readable sensor: "2 backends (llama.cpp, Maya)".
    Stays unavailable when the meter does not expose these metrics (v6 or older).
    """

    _attr_name = "Backends surveillés"
    _attr_translation_key = "backends_monitoring"
    _attr_icon = "mdi:server-network"

    _TYPE_LABELS = {"llamacpp": "llama.cpp", "maya": "Maya",
                    "vllm": "vLLM", "xenitium": "Xenitium",
                    "strata": "Strata"}

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_BACKENDS_COUNT, "backends_monitoring")

    @property
    def native_value(self) -> str | None:
        """Return a human-readable summary of monitored backends."""
        if self.coordinator.data is None:
            return None
        count = self.coordinator.data.get(METRIC_BACKENDS_COUNT)
        types_raw = self.coordinator.data.get(METRIC_BACKENDS_TYPES)
        if count is None or types_raw is None:
            return None
        try:
            count_int = int(count)
        except (ValueError, TypeError):
            return None
        if count_int <= 0:
            return "Aucun backend détecté" if self.hass.config.language == "fr" else "No backend detected"
        # Parse the comma-separated types.
        types_list = [t.strip() for t in str(types_raw).split(",") if t.strip()]
        labels = [self._TYPE_LABELS.get(t, t) for t in types_list]
        label_str = ", ".join(labels)
        if self.hass.config.language == "fr":
            return f"{count_int} backend{'s' if count_int > 1 else ''} ({label_str})"
        return f"{count_int} backend{'s' if count_int > 1 else ''} ({label_str})"


class TokmeterVersionSensor(LlamaMeterSensor):
    """llama-tokmeter version (info metric from meter v7.1+).

    The meter exposes ai:tokmeter_version{version="X.Y.Z"} 1; this sensor
    displays the version string. Unavailable on meters older than v7.1.
    """

    _attr_name = "Version du tokmeter"
    _attr_translation_key = "tokmeter_version"
    _attr_icon = "mdi:tag-outline"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_TOKMETER_VERSION, "tokmeter_version")

    @property
    def native_value(self) -> str | None:
        """Return the meter version string, or None when not exposed."""
        if self.coordinator.data is None:
            return None
        value = self.coordinator.data.get(METRIC_TOKMETER_VERSION)
        if value is None:
            return None
        return str(value)


class AvgTokens3dSensor(LlamaMeterSensor):
    """Average permanent tokens per day over the last 3 days."""

    _attr_name = "Jetons LLM / jour (3 j)"
    _attr_native_unit_of_measurement = "tok/j"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:chart-line"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_AVG_TOKENS_3D, "avg_tokens_3d")

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means unknown -> report unavailable.
        return value < 0


class AvgMoney3dSensor(LlamaMeterSensor):
    """Average money saved (EUR) per day over the last 3 days."""

    _attr_name = "Argent économisé / jour (3 j)"
    _attr_native_unit_of_measurement = "€"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3
    _attr_icon = "mdi:currency-eur"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_AVG_MONEY_3D, "avg_money_3d")

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means unknown -> report unavailable.
        return value < 0


class CacheHitRatioSensor(LlamaMeterSensor):
    """Prompt cache hit ratio over the permanent totals (0..1)."""

    _attr_name = "Taux de cache (prompt)"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3
    _attr_icon = "mdi:memory"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_CACHE_HIT_RATIO, "cache_hit_ratio")

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means unknown -> report unavailable.
        return value < 0


class CacheHitRatio24hSensor(LlamaMeterSensor):
    """Prompt cache hit ratio over the last 24 h (sliding window, 0..1).

    Computed by llama-tokmeter v7.4+ from the Prometheus history
    (increase(cached[24h]) / increase(input[24h])); the entity stays
    unavailable until the meter reports the metric.
    """

    _attr_name = "Taux de cache (prompt, 24 h)"
    _attr_translation_key = "cache_hit_ratio_24h"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3
    _attr_icon = "mdi:memory"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(
            coordinator, entry, METRIC_CACHE_HIT_RATIO_24H, "cache_hit_ratio_24h"
        )

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means unknown (no input tokens in the window) -> unavailable.
        return value < 0


class DecodeSpeedSensor(LlamaMeterSensor):
    """Instant decode throughput (output tokens/s, llama-tokmeter v7.8+).

    Smoothed over 3 polls by the meter; 0 when the engine is not
    generating. Stays unavailable on meters older than v7.8.
    """

    _attr_name = "Débit de décode"
    _attr_translation_key = "decode_speed"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    _attr_unit_of_measurement = "tok/s"
    _attr_icon = "mdi:speed"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_DECODE_SPEED, "decode_speed")


class PromptSpeedSensor(LlamaMeterSensor):
    """Instant prompt-read throughput (prompt tokens/s, llama-tokmeter v7.8+).

    Smoothed over 3 polls by the meter; 0 when the engine is not reading
    the prompt. Stays unavailable on meters older than v7.8.
    """

    _attr_name = "Débit de lecture prompt"
    _attr_translation_key = "prompt_speed"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    _attr_unit_of_measurement = "tok/s"
    _attr_icon = "mdi:file-speed"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_PROMPT_SPEED, "prompt_speed")


class CurrentCallerSensor(LlamaMeterSensor):
    """Caller of the in-flight request (llama-tokmeter v7.5+).

    The meter exposes ai:caller_info{caller,detail,model} 1 while a
    request is active (the series is absent when the engine is idle), so
    this sensor is "unknown" (None) when idle and shows the caller
    category (e.g. openwebui-ui, opencode-cli, n8n-api, n8n:builder,
    inconnu) otherwise. The detail (audit email / n8n thread) and the
    model are exposed as state attributes.
    """

    _attr_name = "Appelant (requête en cours)"
    _attr_translation_key = "current_caller"
    _attr_icon = "mdi:account-clock"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(
            coordinator, entry, METRIC_CALLER_INFO, "current_caller"
        )

    @property
    def native_value(self) -> str | None:
        """Return the caller of the in-flight request, or None when idle."""
        if self.coordinator.data is None:
            return None
        value = self.coordinator.data.get(METRIC_CALLER_INFO)
        if not isinstance(value, dict):
            return None
        caller = value.get("caller")
        return caller or None

    @property
    def extra_state_attributes(self) -> dict:
        """Expose detail (audit user / n8n thread) and model."""
        if self.coordinator.data is None:
            return {}
        value = self.coordinator.data.get(METRIC_CALLER_INFO)
        if not isinstance(value, dict):
            return {}
        attrs: dict = {}
        if value.get("detail"):
            attrs["detail"] = value["detail"]
        if value.get("model"):
            attrs["model"] = value["model"]
        return attrs


class RecentCallersSensor(LlamaMeterSensor):
    """Callers of the recent completed requests (llama-tokmeter v7.5+).

    The state is the caller of the most recent request (index 0); the
    full list (up to 10 entries, most recent first) is exposed as the
    "recent" state attribute. Stays unavailable on meters older than
    v7.5 or with attribution disabled (ATTRIB_ENABLED=false).
    """

    _attr_name = "Derniers appelants"
    _attr_translation_key = "recent_callers"
    _attr_icon = "mdi:history"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(
            coordinator, entry, METRIC_CALLER_RECENT_INFO, "recent_callers"
        )

    @property
    def native_value(self) -> str | None:
        """Return the caller of the most recent completed request."""
        if self.coordinator.data is None:
            return None
        recent = self.coordinator.data.get(METRIC_CALLER_RECENT_INFO)
        if not recent:
            return None
        return recent[0].get("caller") or None

    @property
    def extra_state_attributes(self) -> dict:
        """Expose the full recent list (most recent first)."""
        if self.coordinator.data is None:
            return {}
        recent = self.coordinator.data.get(METRIC_CALLER_RECENT_INFO)
        if not recent:
            return {}
        return {"recent": recent[:10]}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Llama Meter sensors from a config entry."""
    coordinator: LlamaMeterCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            MoneySavedSensor(coordinator, entry),
            MoneySavedChfSensor(coordinator, entry),
            EurChfRateSensor(coordinator, entry),
            AllTokensSensor(coordinator, entry),
            InputTokensSensor(coordinator, entry),
            OutputTokensSensor(coordinator, entry),
            Payback24hSensor(coordinator, entry),
            Payback7dSensor(coordinator, entry),
            Payback3dSensor(coordinator, entry),
            ServerStateSensor(coordinator, entry),
            BackendSensor(coordinator, entry),
            BackendsMonitoringSensor(coordinator, entry),
            TokmeterVersionSensor(coordinator, entry),
            AvgTokens3dSensor(coordinator, entry),
            AvgMoney3dSensor(coordinator, entry),
            CacheHitRatioSensor(coordinator, entry),
            CacheHitRatio24hSensor(coordinator, entry),
            DecodeSpeedSensor(coordinator, entry),
            PromptSpeedSensor(coordinator, entry),
            CurrentCallerSensor(coordinator, entry),
            RecentCallersSensor(coordinator, entry),
            # Compact display sensors (formatted string state, k/M/Md).
            LlamaMeterCompactSensor(
                coordinator,
                entry,
                METRIC_MONEY_SAVED,
                "money_saved_compact",
                "Argent économisé (LLM local) (formaté)",
                "mdi:currency-eur",
            ),
            LlamaMeterCompactSensor(
                coordinator,
                entry,
                METRIC_MONEY_SAVED_CHF,
                "money_saved_chf_compact",
                "Argent économisé (CHF) (formaté)",
                "mdi:alpha-c-box",
            ),
            LlamaMeterCompactSensor(
                coordinator,
                entry,
                METRIC_ALL_TOKENS,
                "all_tokens_compact",
                "Jetons LLM (total) (formaté)",
                "mdi:counter",
            ),
            LlamaMeterCompactSensor(
                coordinator,
                entry,
                METRIC_INPUT_TOKENS,
                "input_tokens_compact",
                "Jetons LLM (input) (formaté)",
                "mdi:arrow-down-bold-circle",
            ),
            LlamaMeterCompactSensor(
                coordinator,
                entry,
                METRIC_OUTPUT_TOKENS,
                "output_tokens_compact",
                "Jetons LLM (output) (formaté)",
                "mdi:arrow-up-bold-circle",
            ),
            LlamaMeterCompactSensor(
                coordinator,
                entry,
                METRIC_AVG_TOKENS_3D,
                "avg_tokens_3d_compact",
                "Jetons LLM / jour (3 j) (formaté)",
                "mdi:chart-line",
            ),
        ]
    )
