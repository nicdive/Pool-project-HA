"""Data coordinator polling Modbus coils and discrete inputs."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .modbus_tcp import ModbusTcpClient, ModbusTcpError

_LOGGER = logging.getLogger(__name__)


class PoolModbusCoordinator(DataUpdateCoordinator[dict[str, list[bool]]]):
    """Poll relay coils and digital inputs."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: ModbusTcpClient,
        relay_count: int,
        input_count: int,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client
        self.relay_count = relay_count
        self.input_count = input_count

    async def _async_update_data(self) -> dict[str, list[bool]]:
        try:
            coils = await self.client.async_read_coils(0, self.relay_count)
            inputs: list[bool] = []
            if self.input_count:
                inputs = await self.client.async_read_discrete_inputs(
                    0, self.input_count
                )
        except ModbusTcpError as err:
            raise UpdateFailed(str(err)) from err
        return {"coils": coils, "inputs": inputs}
