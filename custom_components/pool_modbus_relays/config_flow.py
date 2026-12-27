"""Config flow for Pool Modbus Relays."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_HOST,
    CONF_INPUT_COUNT,
    CONF_INPUTS,
    CONF_INVERT,
    CONF_NAME,
    CONF_PORT,
    CONF_RELAY_COUNT,
    CONF_RELAYS,
    CONF_SCAN_INTERVAL,
    CONF_UNIT_ID,
    DEFAULT_INPUT_COUNT,
    DEFAULT_INPUT_NAMES,
    DEFAULT_PORT,
    DEFAULT_RELAY_COUNT,
    DEFAULT_RELAY_NAMES,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_UNIT_ID,
    DOMAIN,
)
from .modbus_tcp import ModbusTcpClient, default_channel_list


class PoolModbusRelaysConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle initial setup of a Modbus TCP relay board."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input.get(CONF_PORT, DEFAULT_PORT))
            unit_id = int(user_input.get(CONF_UNIT_ID, DEFAULT_UNIT_ID))
            relay_count = int(user_input.get(CONF_RELAY_COUNT, DEFAULT_RELAY_COUNT))
            input_count = int(user_input.get(CONF_INPUT_COUNT, DEFAULT_INPUT_COUNT))

            await self.async_set_unique_id(f"{host}:{port}:{unit_id}")
            self._abort_if_unique_id_configured()

            client = ModbusTcpClient(host, port, unit_id)
            if not await client.async_ping():
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"Pool relais ({host})",
                    data={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_UNIT_ID: unit_id,
                        CONF_RELAY_COUNT: relay_count,
                        CONF_INPUT_COUNT: input_count,
                        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
                    },
                    options={
                        CONF_RELAYS: default_channel_list(
                            DEFAULT_RELAY_NAMES, relay_count
                        ),
                        CONF_INPUTS: default_channel_list(
                            DEFAULT_INPUT_NAMES, input_count
                        ),
                        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): selector.TextSelector(),
                vol.Optional(CONF_PORT, default=DEFAULT_PORT): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=65535, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_UNIT_ID, default=DEFAULT_UNIT_ID
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=247, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_RELAY_COUNT, default=DEFAULT_RELAY_COUNT
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=32, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_INPUT_COUNT, default=DEFAULT_INPUT_COUNT
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=32, mode=selector.NumberSelectorMode.BOX
                    )
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PoolModbusRelaysOptionsFlow()


class PoolModbusRelaysOptionsFlow(OptionsFlow):
    """Rename relays / inputs and set scan interval."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        relay_count = int(self.config_entry.data.get(CONF_RELAY_COUNT, DEFAULT_RELAY_COUNT))
        input_count = int(self.config_entry.data.get(CONF_INPUT_COUNT, DEFAULT_INPUT_COUNT))
        relays = list(
            self.config_entry.options.get(CONF_RELAYS)
            or default_channel_list(DEFAULT_RELAY_NAMES, relay_count)
        )
        inputs = list(
            self.config_entry.options.get(CONF_INPUTS)
            or default_channel_list(DEFAULT_INPUT_NAMES, input_count)
        )

        if user_input is not None:
            new_relays = []
            for index in range(relay_count):
                new_relays.append(
                    {
                        "channel": index,
                        CONF_NAME: str(
                            user_input.get(f"relay_{index}", relays[index][CONF_NAME])
                        ).strip()
                        or relays[index][CONF_NAME],
                        CONF_INVERT: False,
                    }
                )
            new_inputs = []
            for index in range(input_count):
                new_inputs.append(
                    {
                        "channel": index,
                        CONF_NAME: str(
                            user_input.get(f"input_{index}", inputs[index][CONF_NAME])
                        ).strip()
                        or inputs[index][CONF_NAME],
                        CONF_INVERT: bool(
                            user_input.get(
                                f"invert_{index}",
                                inputs[index].get(CONF_INVERT, False),
                            )
                        ),
                    }
                )
            return self.async_create_entry(
                title="",
                data={
                    CONF_RELAYS: new_relays,
                    CONF_INPUTS: new_inputs,
                    CONF_SCAN_INTERVAL: int(
                        user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                    ),
                },
            )

        fields: dict[Any, Any] = {
            vol.Optional(
                CONF_SCAN_INTERVAL,
                default=int(
                    self.config_entry.options.get(
                        CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                    )
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=2, max=60, mode=selector.NumberSelectorMode.BOX
                )
            )
        }
        for index in range(relay_count):
            fields[
                vol.Optional(f"relay_{index}", default=relays[index][CONF_NAME])
            ] = selector.TextSelector()
        for index in range(input_count):
            fields[
                vol.Optional(f"input_{index}", default=inputs[index][CONF_NAME])
            ] = selector.TextSelector()
            fields[
                vol.Optional(
                    f"invert_{index}",
                    default=bool(inputs[index].get(CONF_INVERT, False)),
                )
            ] = selector.BooleanSelector()

        return self.async_show_form(step_id="init", data_schema=vol.Schema(fields))
