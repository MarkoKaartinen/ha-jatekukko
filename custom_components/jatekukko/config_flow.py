"""Config flow for Jätekukko."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback

from .api import JatekukkoApi, JatekukkoAuthError, JatekukkoError
from .const import (
    CONF_CALENDAR_NAMES,
    CONF_PASSWORD,
    CONF_UPDATE_INTERVAL_HOURS,
    CONF_USERNAME,
    DEFAULT_UPDATE_INTERVAL_HOURS,
    DOMAIN,
)


def _default_name(service_name: str) -> str:
    """Provide short, stable English defaults for common waste types."""
    lower_name = service_name.lower()
    if "bio" in lower_name:
        return "Bio waste emptying"
    if "sekajäte" in lower_name:
        return "Mixed waste emptying"
    return f"{service_name} emptying"


class JatekukkoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a Jätekukko config flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._credentials: dict[str, str] = {}
        self._services: list[dict[str, Any]] = []

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Ask for account credentials and validate them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            api = JatekukkoApi(self.hass, user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
            try:
                await api.async_login()
                self._services = await api.async_get_services()
            except JatekukkoAuthError:
                errors["base"] = "invalid_auth"
            except JatekukkoError:
                errors["base"] = "cannot_connect"
            else:
                self._credentials = user_input
                return await self.async_step_calendar_names()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_USERNAME): str, vol.Required(CONF_PASSWORD): str}),
            errors=errors,
        )

    async def async_step_calendar_names(self, user_input: dict[str, Any] | None = None):
        """Ask for a user-editable calendar name for every service."""
        if user_input is not None:
            update_interval_hours = user_input.pop(CONF_UPDATE_INTERVAL_HOURS)
            return self.async_create_entry(
                title="Jätekukko",
                data=self._credentials,
                options={
                    CONF_CALENDAR_NAMES: user_input,
                    CONF_UPDATE_INTERVAL_HOURS: update_interval_hours,
                },
            )
        schema_fields = {
            vol.Required(
                CONF_UPDATE_INTERVAL_HOURS,
                default=DEFAULT_UPDATE_INTERVAL_HOURS,
            ): vol.All(vol.Coerce(int), vol.Range(min=1, max=24)),
        }
        schema_fields.update({
            vol.Required(service["key"], default=_default_name(service["name"])): str
            for service in self._services
        })
        schema = vol.Schema(schema_fields)
        return self.async_show_form(step_id="calendar_names", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        """Expose calendar update interval in integration options."""
        return JatekukkoOptionsFlow()


class JatekukkoOptionsFlow(config_entries.OptionsFlowWithReload):
    """Manage Jätekukko options."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Set the refresh interval."""
        if user_input is not None:
            return self.async_create_entry(
                title="", data={**self.config_entry.options, **user_input}
            )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(
                    CONF_UPDATE_INTERVAL_HOURS,
                    default=self.config_entry.options.get(
                        CONF_UPDATE_INTERVAL_HOURS, DEFAULT_UPDATE_INTERVAL_HOURS
                    ),
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=24)),
            }),
        )
