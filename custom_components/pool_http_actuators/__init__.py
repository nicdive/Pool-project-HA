"""Pool HTTP Actuators — HTTP relays and the Poolex Dreamline bridge."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_API_TOKEN,
    CONF_COMMANDS_ENABLED,
    CONF_HOST,
    CONF_KIND,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    KIND_DREAMLINE,
)
from .dreamline_api import DreamlineApi
from .dreamline_coordinator import DreamlineCoordinator
from .http_client import PoolHttpClient

HTTP_PLATFORMS: list[Platform] = [Platform.SWITCH]
DREAMLINE_PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

type PoolConfigEntry = ConfigEntry[PoolHttpClient | DreamlineCoordinator]
# Kept for the existing switch platform imports.
PoolHttpConfigEntry = PoolConfigEntry


def _is_dreamline(entry: ConfigEntry) -> bool:
    return entry.data.get(CONF_KIND) == KIND_DREAMLINE


def _platforms(entry: ConfigEntry) -> list[Platform]:
    return DREAMLINE_PLATFORMS if _is_dreamline(entry) else HTTP_PLATFORMS


async def async_setup_entry(hass: HomeAssistant, entry: PoolConfigEntry) -> bool:
    """Set up one HTTP controller or one Dreamline bridge."""
    host: str = entry.data[CONF_HOST]
    port: int = entry.data.get(CONF_PORT, DEFAULT_PORT)
    session = async_get_clientsession(hass)

    if _is_dreamline(entry):
        token: str = entry.data.get(CONF_API_TOKEN, "")
        interval: int = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
        api = DreamlineApi(session, host, port, token)
        coordinator = DreamlineCoordinator(hass, api, interval)
        await coordinator.async_config_entry_first_refresh()
        commands_enabled = bool(entry.options.get(CONF_COMMANDS_ENABLED, False))
        if bool(coordinator.data.get("commands_enabled")) != commands_enabled:
            await coordinator.async_command({"commands_enabled": commands_enabled})
        entry.runtime_data = coordinator
    else:
        entry.runtime_data = PoolHttpClient(session, host, port)

    await hass.config_entries.async_forward_entry_setups(entry, _platforms(entry))
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PoolConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, _platforms(entry))


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
