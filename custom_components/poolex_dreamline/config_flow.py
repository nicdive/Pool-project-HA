"""Config flow for Poolex Dreamline."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DreamlineApi, DreamlineApiError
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


class DreamlineConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the ESP bridge address."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input.get(CONF_PORT, DEFAULT_PORT))
            token = str(user_input.get(CONF_API_TOKEN, "")).strip()

            await self.async_set_unique_id(f"{host}:{port}")
            self._abort_if_unique_id_configured()

            api = DreamlineApi(async_get_clientsession(self.hass), host, port, token)
            try:
                status = await api.async_status()
            except DreamlineApiError:
                errors["base"] = "cannot_connect"
            else:
                if status.get("model") != "dreamline":
                    errors["base"] = "unexpected_device"
                else:
                    return self.async_create_entry(
                        title=f"Dreamline ({host})",
                        data={
                            CONF_HOST: host,
                            CONF_PORT: port,
                            CONF_API_TOKEN: token,
                        },
                        options={
                            CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
                            CONF_COMMANDS_ENABLED: False,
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
                vol.Optional(CONF_API_TOKEN, default=""): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return DreamlineOptionsFlow()


class DreamlineOptionsFlow(OptionsFlow):
    """Polling interval and command lock."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=5, max=120, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    CONF_COMMANDS_ENABLED,
                    default=options.get(CONF_COMMANDS_ENABLED, False),
                ): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
