"""Poolex Dreamline heat pump via the local ESP bridge."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DreamlineApi
from .const import (
    CONF_API_TOKEN,
    CONF_COMMANDS_ENABLED,
    CONF_HOST,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .coordinator import DreamlineCoordinator

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

type DreamlineConfigEntry = ConfigEntry[DreamlineCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: DreamlineConfigEntry) -> bool:
    """Set up Dreamline from a config entry."""
    host: str = entry.data[CONF_HOST]
    port: int = entry.data.get(CONF_PORT, DEFAULT_PORT)
    token: str = entry.data.get(CONF_API_TOKEN, "")
    interval: int = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

    api = DreamlineApi(async_get_clientsession(hass), host, port, token)
    coordinator = DreamlineCoordinator(hass, api, interval)
    await coordinator.async_config_entry_first_refresh()

    # Mirror the Home Assistant option onto the bridge. The firmware boots
    # with commands disabled until this call, or until the option is enabled.
    commands_enabled = bool(entry.options.get(CONF_COMMANDS_ENABLED, False))
    if bool(coordinator.data.get("commands_enabled")) != commands_enabled:
        await coordinator.async_command({"commands_enabled": commands_enabled})

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DreamlineConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after options change."""
    await hass.config_entries.async_reload(entry.entry_id)
