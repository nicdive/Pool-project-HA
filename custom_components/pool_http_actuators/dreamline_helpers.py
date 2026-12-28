"""Command helper shared by the platforms."""

from __future__ import annotations

from typing import Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed

from .dreamline_coordinator import DreamlineCoordinator


async def command_or_raise(coordinator: DreamlineCoordinator, payload: dict[str, Any]) -> None:
    """Send a bridge command and surface a Home Assistant error on failure."""
    try:
        await coordinator.async_command(payload)
    except UpdateFailed as err:
        raise HomeAssistantError(str(err)) from err
