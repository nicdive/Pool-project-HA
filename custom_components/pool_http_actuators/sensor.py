"""Sensors reported by the Dreamline."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PoolConfigEntry
from .const import CONF_KIND, KIND_DREAMLINE
from .dreamline_coordinator import DreamlineCoordinator
from .dreamline_entity import DreamlineEntity

ERROR_LABELS = {
    0: "none",
    4: "pd",
}


@dataclass(frozen=True, kw_only=True)
class DreamlineSensorDescription(SensorEntityDescription):
    """Sensor description with the status field it reads."""

    value_key: str
    needs: str = "status_ready"


SENSORS: tuple[DreamlineSensorDescription, ...] = (
    DreamlineSensorDescription(
        key="water_in",
        value_key="water_in",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    DreamlineSensorDescription(
        key="water_out",
        value_key="water_out",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    DreamlineSensorDescription(
        key="coil",
        value_key="coil",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    DreamlineSensorDescription(
        key="circuit",
        value_key="circuit",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    DreamlineSensorDescription(
        key="outdoor",
        value_key="outdoor",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    DreamlineSensorDescription(
        key="fan_timer",
        value_key="fan_timer",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DreamlineSensorDescription(
        key="pump_timer",
        value_key="pump_timer",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DreamlineSensorDescription(
        key="error_code",
        value_key="error_code",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    if entry.data.get(CONF_KIND) != KIND_DREAMLINE:
        return
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        DreamlineSensor(coordinator, entry.entry_id, description) for description in SENSORS
    ]
    entities.append(DreamlineErrorSensor(coordinator, entry.entry_id))
    async_add_entities(entities)


class DreamlineSensor(DreamlineEntity, SensorEntity):
    """Numeric value from the last status frame."""

    entity_description: DreamlineSensorDescription

    def __init__(
        self,
        coordinator: DreamlineCoordinator,
        entry_id: str,
        description: DreamlineSensorDescription,
    ) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get(self.entity_description.needs))

    @property
    def native_value(self) -> float | int | None:
        value = (self.coordinator.data or {}).get(self.entity_description.value_key)
        return None if value is None else value


class DreamlineErrorSensor(DreamlineEntity, SensorEntity):
    """Named error when the code is known, otherwise the raw code."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["none", "pd", "other"]

    def __init__(self, coordinator: DreamlineCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "error")

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get("status_ready"))

    @property
    def native_value(self) -> str | None:
        code = (self.coordinator.data or {}).get("error_code")
        if code is None:
            return None
        return ERROR_LABELS.get(int(code), "other")
