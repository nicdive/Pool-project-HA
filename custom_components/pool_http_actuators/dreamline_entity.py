"""Shared entity helpers."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .dreamline_coordinator import DreamlineCoordinator


class DreamlineEntity(CoordinatorEntity[DreamlineCoordinator]):
    """Base entity bound to one bridge."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DreamlineCoordinator, entry_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_translation_key = key
        host = coordinator.api.base_url
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Dreamline 150",
            manufacturer=MANUFACTURER,
            model=MODEL,
            configuration_url=host,
        )

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get("linked"))
