"""Boolean settings."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DreamlineConfigEntry
from .coordinator import DreamlineCoordinator
from .entity import DreamlineEntity
from .helpers import command_or_raise


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DreamlineConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            DreamlineSwitch(coordinator, entry.entry_id, "power", "on", None),
            DreamlineSwitch(
                coordinator,
                entry.entry_id,
                "auto_restart",
                "auto_restart",
                EntityCategory.CONFIG,
            ),
            DreamlineSwitch(
                coordinator,
                entry.entry_id,
                "special_ctrl",
                "special_ctrl",
                EntityCategory.CONFIG,
            ),
        ]
    )


class DreamlineSwitch(DreamlineEntity, SwitchEntity):
    """Power, auto-restart or special control flag."""

    def __init__(
        self,
        coordinator: DreamlineCoordinator,
        entry_id: str,
        key: str,
        field: str,
        category: EntityCategory | None,
    ) -> None:
        super().__init__(coordinator, entry_id, key)
        self._field = field
        self._attr_entity_category = category

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get("settings_ready"))

    @property
    def is_on(self) -> bool | None:
        value = (self.coordinator.data or {}).get(self._field)
        return None if value is None else bool(value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await command_or_raise(self.coordinator, {self._field: True})

    async def async_turn_off(self, **kwargs: Any) -> None:
        await command_or_raise(self.coordinator, {self._field: False})
