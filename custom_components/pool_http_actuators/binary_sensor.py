"""Binary sensors for link, running state and faults."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import PoolConfigEntry
from .const import CONF_KIND, KIND_DREAMLINE
from .dreamline_coordinator import DreamlineCoordinator
from .dreamline_entity import DreamlineEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    if entry.data.get(CONF_KIND) != KIND_DREAMLINE:
        return
    coordinator = entry.runtime_data
    async_add_entities(
        [
            DreamlineLinkSensor(coordinator, entry.entry_id),
            DreamlineRunningSensor(coordinator, entry.entry_id),
            DreamlineProblemSensor(coordinator, entry.entry_id),
        ]
    )


class DreamlineLinkSensor(DreamlineEntity, BinarySensorEntity):
    """True while the bridge has received a recent bus frame."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: DreamlineCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "link")

    @property
    def available(self) -> bool:
        return CoordinatorEntity.available.fget(self)

    @property
    def is_on(self) -> bool | None:
        return bool((self.coordinator.data or {}).get("linked"))


class DreamlineRunningSensor(DreamlineEntity, BinarySensorEntity):
    """True when the fan timer is non-zero."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: DreamlineCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "running")

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get("status_ready"))

    @property
    def is_on(self) -> bool | None:
        return bool((self.coordinator.data or {}).get("running"))


class DreamlineProblemSensor(DreamlineEntity, BinarySensorEntity):
    """True when the pump reports a non-zero error code."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: DreamlineCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "problem")

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get("status_ready"))

    @property
    def is_on(self) -> bool | None:
        code = (self.coordinator.data or {}).get("error_code")
        return None if code is None else int(code) != 0
