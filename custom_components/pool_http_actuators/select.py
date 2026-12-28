"""Mode selectors."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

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
    coordinator = entry.runtime_data
    async_add_entities(
        [
            DreamlineSelect(
                coordinator,
                entry.entry_id,
                "op_mode",
                ["heat_only", "cold_only", "both"],
            ),
            DreamlineSelect(
                coordinator,
                entry.entry_id,
                "action",
                ["heat", "cool"],
            ),
        ]
    )


class DreamlineSelect(DreamlineEntity, SelectEntity):
    """Operating mode or heat/cool action."""

    def __init__(
        self,
        coordinator: DreamlineCoordinator,
        entry_id: str,
        key: str,
        options: list[str],
    ) -> None:
        super().__init__(coordinator, entry_id, key)
        self._key = key
        self._attr_options = options

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get("settings_ready"))

    @property
    def current_option(self) -> str | None:
        value = (self.coordinator.data or {}).get(self._key)
        return None if value is None else str(value)

    async def async_select_option(self, option: str) -> None:
        await command_or_raise(self.coordinator, {self._key: option})
