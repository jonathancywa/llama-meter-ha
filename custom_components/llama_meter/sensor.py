"""Sensor platform for the Llama Meter integration."""

from __future__ import annotations

import logging

from homeassistant.components.sensor import (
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
    METRIC_AVG_MONEY_3D,
    METRIC_AVG_TOKENS_3D,
    METRIC_CACHE_HIT_RATIO,
    METRIC_EUR_CHF_RATE,
    METRIC_INPUT_TOKENS,
    METRIC_MONEY_SAVED,
    METRIC_MONEY_SAVED_CHF,
    METRIC_OUTPUT_TOKENS,
    METRIC_PAYBACK_24H,
    METRIC_PAYBACK_7D,
    METRIC_SERVER_STATE,
)
from .coordinator import LlamaMeterCoordinator, NOT_PROFITABLE

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1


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


class ServerStateSensor(LlamaMeterSensor):
    """Live llama.cpp server state (0 idle, 1 prompt, 2 generating)."""

    _attr_name = "État du serveur LLM"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:server"

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, METRIC_SERVER_STATE, "server_state")

    def _is_unavailable_value(self, value: float) -> bool:
        # -1 means unknown -> report unavailable.
        return value < 0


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
            ServerStateSensor(coordinator, entry),
            AvgTokens3dSensor(coordinator, entry),
            AvgMoney3dSensor(coordinator, entry),
            CacheHitRatioSensor(coordinator, entry),
        ]
    )
