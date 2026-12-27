"""Switch platform for Modbus relays."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import PoolModbusConfigEntry
from .const import (
    CONF_CHANNEL,
    CONF_HOST,
    CONF_NAME,
    CONF_PORT,
    CONF_RELAYS,
    CONF_UNIT_ID,
    DEFAULT_PORT,
    DEFAULT_RELAY_NAMES,
    DEFAULT_UNIT_ID,
    DOMAIN,
)
from .coordinator import PoolModbusCoordinator
from .modbus_tcp import ModbusTcpError, default_channel_list

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolModbusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    relays = entry.options.get(CONF_RELAYS) or default_channel_list(
        DEFAULT_RELAY_NAMES, coordinator.relay_count
    )
    async_add_entities(
        [PoolModbusRelaySwitch(entry, coordinator, channel) for channel in relays]
    )


class PoolModbusRelaySwitch(CoordinatorEntity[PoolModbusCoordinator], SwitchEntity):
    """One relay coil."""

    _attr_has_entity_name = False

    def __init__(
        self,
        entry: PoolModbusConfigEntry,
        coordinator: PoolModbusCoordinator,
        channel: dict[str, Any],
    ) -> None:
        super().__init__(coordinator)
        self._channel = int(channel[CONF_CHANNEL])
        self._attr_name = str(channel[CONF_NAME])
        host = entry.data[CONF_HOST]
        port = entry.data.get(CONF_PORT, DEFAULT_PORT)
        unit_id = entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)
        self._attr_unique_id = f"{entry.entry_id}_relay_{self._channel}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}:{port}:{unit_id}")},
            name=f"Pool relais ({host})",
            manufacturer="Waveshare / Modbus TCP",
            model="Ethernet relay board",
        )

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data or {}
        coils = data.get("coils") or []
        if self._channel >= len(coils):
            return None
        return bool(coils[self._channel])

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_write(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_write(False)

    async def _async_write(self, on: bool) -> None:
        try:
            await self.coordinator.client.async_write_coil(self._channel, on)
        except ModbusTcpError as err:
            _LOGGER.error("Relay %s write failed: %s", self.name, err)
            raise HomeAssistantError(f"Relais « {self.name} » : {err}") from err
        await self.coordinator.async_request_refresh()
