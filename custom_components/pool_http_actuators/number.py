"""Writable numeric settings."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberEntityDescription
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PoolConfigEntry
from .const import CONF_KIND, KIND_DREAMLINE
from .dreamline_coordinator import DreamlineCoordinator
from .dreamline_entity import DreamlineEntity
from .dreamline_helpers import command_or_raise


@dataclass(frozen=True, kw_only=True)
class DreamlineNumberDescription(NumberEntityDescription):
    """Number backed by one command field."""

    command_key: str


NUMBERS: tuple[DreamlineNumberDescription, ...] = (
    DreamlineNumberDescription(
        key="defrost_auto_enable_time",
        command_key="defrost_auto_enable_time",
        native_min_value=30,
        native_max_value=90,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="defrost_enable_temp",
        command_key="defrost_enable_temp",
        native_min_value=1,
        native_max_value=30,
        native_step=1,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="defrost_disable_temp",
        command_key="defrost_disable_temp",
        native_min_value=2,
        native_max_value=30,
        native_step=1,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="defrost_max_duration",
        command_key="defrost_max_duration",
        native_min_value=0,
        native_max_value=15,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="restart_offset",
        command_key="restart_offset",
        native_min_value=2,
        native_max_value=10,
        native_step=1,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="compressor_stop_margin",
        command_key="compressor_stop_margin",
        native_min_value=0,
        native_max_value=3,
        native_step=1,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="thermal_protection",
        command_key="thermal_protection",
        native_min_value=90,
        native_max_value=120,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="maximum_temp",
        command_key="maximum_temp",
        native_min_value=40,
        native_max_value=65,
        native_step=1,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.CONFIG,
    ),
    DreamlineNumberDescription(
        key="stop_when_reached_delay",
        command_key="stop_when_reached_delay",
        native_min_value=3,
        native_max_value=20,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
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
    async_add_entities(
        DreamlineNumber(coordinator, entry.entry_id, description) for description in NUMBERS
    )


class DreamlineNumber(DreamlineEntity, NumberEntity):
    """One setting from the control frame."""

    entity_description: DreamlineNumberDescription

    def __init__(
        self,
        coordinator: DreamlineCoordinator,
        entry_id: str,
        description: DreamlineNumberDescription,
    ) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        data = self.coordinator.data or {}
        return super().available and bool(data.get("settings_ready"))

    @property
    def native_value(self) -> float | None:
        value = (self.coordinator.data or {}).get(self.entity_description.command_key)
        return None if value is None else float(value)

    async def async_set_native_value(self, value: float) -> None:
        await command_or_raise(
            self.coordinator,
            {self.entity_description.command_key: int(value)},
        )
