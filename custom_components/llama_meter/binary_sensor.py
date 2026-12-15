"""Binary sensor platform for the Llama Meter integration."""

from __future__ import annotations

import logging

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, METRIC_TOKMETER_UP
from .coordinator import LlamaMeterCoordinator

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1


class TokmeterUpBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Binary sensor reporting whether the tokmeter is online."""

    _attr_name = "Tokmeter en ligne"
    _attr_translation_key = "tokmeter_up"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_should_poll = False

    def __init__(
        self, coordinator: LlamaMeterCoordinator, entry: ConfigEntry
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{METRIC_TOKMETER_UP}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Llama Meter",
            manufacturer="Llama Meter",
            model="llama-tokmeter",
        )

    @property
    def is_on(self) -> bool | None:
        """Return True when tokmeter_up == 1, None when unknown."""
        if self.coordinator.data is None:
            return None
        value = self.coordinator.data.get(METRIC_TOKMETER_UP)
        if value is None:
            return None
        return value == 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Llama Meter binary sensors from a config entry."""
    coordinator: LlamaMeterCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TokmeterUpBinarySensor(coordinator, entry)])
