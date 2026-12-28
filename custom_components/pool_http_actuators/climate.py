"""Climate entity for the Dreamline heat pump."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import PoolConfigEntry
from .const import CONF_KIND, KIND_DREAMLINE
from .dreamline_coordinator import DreamlineCoordinator
from .dreamline_entity import DreamlineEntity
from .dreamline_helpers import command_or_raise


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    if entry.data.get(CONF_KIND) != KIND_DREAMLINE:
        return
    async_add_entities([DreamlineClimate(entry.runtime_data, entry.entry_id)])


class DreamlineClimate(DreamlineEntity, ClimateEntity):
    """Heat, cool, auto and off, with the pool inlet as current temperature."""

    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1
    _attr_min_temp = 15
    _attr_max_temp = 40
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL, HVACMode.HEAT_COOL]
    _attr_name = None

    def __init__(self, coordinator: DreamlineCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "climate")
        self._attr_translation_key = None

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return (
            CoordinatorEntity.available.fget(self)
            and bool(data.get("linked"))
            and bool(data.get("settings_ready"))
        )

    @property
    def current_temperature(self) -> float | None:
        value = (self.coordinator.data or {}).get("water_in")
        return None if value is None else float(value)

    @property
    def target_temperature(self) -> float | None:
        value = (self.coordinator.data or {}).get("target_temp")
        return None if value is None else float(value)

    @property
    def hvac_mode(self) -> HVACMode | None:
        data = self.coordinator.data or {}
        if not data.get("settings_ready"):
            return None
        if not data.get("on"):
            return HVACMode.OFF
        mode = data.get("op_mode")
        if mode == "cold_only":
            return HVACMode.COOL
        if mode == "both":
            return HVACMode.HEAT_COOL
        return HVACMode.HEAT

    @property
    def hvac_action(self) -> HVACAction | None:
        data = self.coordinator.data or {}
        if not data.get("on"):
            return HVACAction.OFF
        if not data.get("running"):
            return HVACAction.IDLE
        if data.get("action") == "cool":
            return HVACAction.COOLING
        return HVACAction.HEATING

    async def async_set_temperature(self, **kwargs: Any) -> None:
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        await command_or_raise(self.coordinator, {"target_temp": int(temperature)})

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        mapping = {
            HVACMode.OFF: "off",
            HVACMode.HEAT: "heat",
            HVACMode.COOL: "cool",
            HVACMode.HEAT_COOL: "heat_cool",
        }
        command = mapping.get(hvac_mode)
        if command is None:
            raise HomeAssistantError(f"Mode non pris en charge : {hvac_mode}")
        await command_or_raise(self.coordinator, {"hvac_mode": command})

    async def async_turn_on(self) -> None:
        await command_or_raise(self.coordinator, {"on": True})

    async def async_turn_off(self) -> None:
        await command_or_raise(self.coordinator, {"on": False})
