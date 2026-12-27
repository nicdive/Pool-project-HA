"""Pool Modbus Relays — Ethernet relay board for Home Assistant."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_HOST,
    CONF_INPUT_COUNT,
    CONF_PORT,
    CONF_RELAY_COUNT,
    CONF_SCAN_INTERVAL,
    CONF_UNIT_ID,
    DEFAULT_INPUT_COUNT,
    DEFAULT_PORT,
    DEFAULT_RELAY_COUNT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TIMEOUT,
    DEFAULT_UNIT_ID,
)
from .coordinator import PoolModbusCoordinator
from .modbus_tcp import ModbusTcpClient

PLATFORMS: list[Platform] = [Platform.SWITCH, Platform.BINARY_SENSOR]

type PoolModbusConfigEntry = ConfigEntry[PoolModbusCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: PoolModbusConfigEntry) -> bool:
    """Set up Pool Modbus Relays from a config entry."""
    host: str = entry.data[CONF_HOST]
    port: int = entry.data.get(CONF_PORT, DEFAULT_PORT)
    unit_id: int = entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)
    relay_count: int = int(entry.data.get(CONF_RELAY_COUNT, DEFAULT_RELAY_COUNT))
    input_count: int = int(entry.data.get(CONF_INPUT_COUNT, DEFAULT_INPUT_COUNT))
    scan_interval: int = int(
        entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
    )

    client = ModbusTcpClient(host, port, unit_id, timeout=DEFAULT_TIMEOUT)
    coordinator = PoolModbusCoordinator(
        hass, client, relay_count, input_count, scan_interval
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PoolModbusConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
