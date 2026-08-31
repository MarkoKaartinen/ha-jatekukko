"""Config flow for Jätekukko."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import JatekukkoApi, JatekukkoAuthError, JatekukkoError
from .const import (
    CONF_PASSWORD,
    CONF_UPDATE_INTERVAL_HOURS,
    CONF_USERNAME,
    DEFAULT_UPDATE_INTERVAL_HOURS,
    DOMAIN,
)

UPDATE_INTERVAL_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=[
            SelectOptionDict(value="1", label="Every hour"),
            SelectOptionDict(value="2", label="Every 2 hours"),
            SelectOptionDict(value="4", label="Every 4 hours"),
            SelectOptionDict(value="6", label="Every 6 hours (recommended)"),
            SelectOptionDict(value="12", label="Every 12 hours"),
            SelectOptionDict(value="24", label="Every 24 hours"),
        ],
        translation_key="update_interval",
        mode=SelectSelectorMode.DROPDOWN,
    )
)


class JatekukkoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a Jätekukko config flow."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Ask for account credentials and validate them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            api = JatekukkoApi(self.hass, user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
            try:
                await api.async_login()
                await api.async_get_services()
            except JatekukkoAuthError:
                errors["base"] = "invalid_auth"
            except JatekukkoError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title="Jätekukko",
                    data=user_input,
                    options={CONF_UPDATE_INTERVAL_HOURS: DEFAULT_UPDATE_INTERVAL_HOURS},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_USERNAME): str, vol.Required(CONF_PASSWORD): str}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        """Expose integration options."""
        return JatekukkoOptionsFlow()


class JatekukkoOptionsFlow(config_entries.OptionsFlowWithReload):
    """Manage Jätekukko options."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Set the refresh interval."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(
                    CONF_UPDATE_INTERVAL_HOURS,
                    default=str(
                        self.config_entry.options.get(
                            CONF_UPDATE_INTERVAL_HOURS, DEFAULT_UPDATE_INTERVAL_HOURS
                        )
                    ),
                ): vol.All(UPDATE_INTERVAL_SELECTOR, vol.Coerce(int)),
            }),
        )
