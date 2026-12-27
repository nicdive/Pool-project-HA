"""Binary sensors for Modbus discrete inputs."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import PoolModbusConfigEntry
from .const import (
    CONF_CHANNEL,
    CONF_HOST,
    CONF_INPUTS,
    CONF_INVERT,
    CONF_NAME,
    CONF_PORT,
    CONF_UNIT_ID,
    DEFAULT_INPUT_NAMES,
    DEFAULT_PORT,
    DEFAULT_UNIT_ID,
    DOMAIN,
)
from .coordinator import PoolModbusCoordinator
from .modbus_tcp import default_channel_list


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolModbusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if coordinator.input_count <= 0:
        return
    inputs = entry.options.get(CONF_INPUTS) or default_channel_list(
        DEFAULT_INPUT_NAMES, coordinator.input_count
    )
    async_add_entities(
        [PoolModbusInputSensor(entry, coordinator, channel) for channel in inputs]
    )


class PoolModbusInputSensor(
    CoordinatorEntity[PoolModbusCoordinator], BinarySensorEntity
):
    """One discrete input (dry contact)."""

    _attr_has_entity_name = False

    def __init__(
        self,
        entry: PoolModbusConfigEntry,
        coordinator: PoolModbusCoordinator,
        channel: dict[str, Any],
    ) -> None:
        super().__init__(coordinator)
        self._channel = int(channel[CONF_CHANNEL])
        self._invert = bool(channel.get(CONF_INVERT, False))
        self._attr_name = str(channel[CONF_NAME])
        host = entry.data[CONF_HOST]
        port = entry.data.get(CONF_PORT, DEFAULT_PORT)
        unit_id = entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)
        self._attr_unique_id = f"{entry.entry_id}_input_{self._channel}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}:{port}:{unit_id}")},
            name=f"Pool relais ({host})",
            manufacturer="Waveshare / Modbus TCP",
            model="Ethernet relay board",
        )

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data or {}
        inputs = data.get("inputs") or []
        if self._channel >= len(inputs):
            return None
        value = bool(inputs[self._channel])
        return (not value) if self._invert else value

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success
