"""Poll the Dreamline bridge and keep the last accepted command."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .dreamline_api import DreamlineApi, DreamlineApiError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class DreamlineCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch /api/status on an interval."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: DreamlineApi,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.api.async_status()
        except DreamlineApiError as err:
            raise UpdateFailed(str(err)) from err

    async def async_command(self, payload: dict[str, Any]) -> None:
        """Send a command, then refresh from the bridge."""
        try:
            data = await self.api.async_command(payload)
        except DreamlineApiError as err:
            raise UpdateFailed(str(err)) from err
        self.async_set_updated_data(data)
