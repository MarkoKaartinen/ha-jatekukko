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
    CONF_CALENDAR_NAME,
    CONF_CALENDAR_NAMES,
    CONF_PASSWORD,
    CONF_SERVICE,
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
        """Show the available configuration categories."""
        return self.async_show_menu(
            step_id="init", menu_options=["update_interval", "calendar_names"]
        )

    async def async_step_update_interval(self, user_input: dict[str, Any] | None = None):
        """Set the refresh interval."""
        if user_input is not None:
            options = dict(self.config_entry.options)
            options.update(user_input)
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="update_interval",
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

    @property
    def _services(self) -> list[dict[str, Any]]:
        """Return the services detected for this config entry."""
        runtime_data = self.config_entry.runtime_data
        return runtime_data.data if runtime_data is not None else []

    @property
    def _custom_names(self) -> dict[str, str]:
        """Return pending calendar name overrides."""
        if not hasattr(self, "_pending_calendar_names"):
            self._pending_calendar_names = dict(
                self.config_entry.options.get(CONF_CALENDAR_NAMES, {})
            )
        return self._pending_calendar_names

    async def async_step_calendar_names(self, user_input: dict[str, Any] | None = None):
        """Select a calendar whose name should be customized."""
        if not self._services:
            return self.async_abort(reason="no_services")

        if user_input is not None:
            selected_service = user_input[CONF_SERVICE]
            if selected_service == "__done__":
                options = dict(self.config_entry.options)
                options[CONF_CALENDAR_NAMES] = self._custom_names
                return self.async_create_entry(title="", data=options)
            self._selected_service = selected_service
            return await self.async_step_calendar_name()

        services = [
            SelectOptionDict(
                value=service["key"],
                label=self._custom_names.get(service["key"], service["name"]),
            )
            for service in self._services
        ]
        services.append(SelectOptionDict(value="__done__", label="Finish"))
        return self.async_show_form(
            step_id="calendar_names",
            data_schema=vol.Schema({
                vol.Required(CONF_SERVICE): SelectSelector(
                    SelectSelectorConfig(
                        options=services,
                        translation_key="calendar_service",
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                )
            }),
        )

    async def async_step_calendar_name(self, user_input: dict[str, Any] | None = None):
        """Set or clear the custom name for one calendar."""
        service = next(
            item for item in self._services if item["key"] == self._selected_service
        )
        if user_input is not None:
            custom_name = user_input[CONF_CALENDAR_NAME].strip()
            if custom_name:
                self._custom_names[service["key"]] = custom_name
            else:
                self._custom_names.pop(service["key"], None)
            return await self.async_step_calendar_names()

        return self.async_show_form(
            step_id="calendar_name",
            data_schema=vol.Schema({
                vol.Required(
                    CONF_CALENDAR_NAME,
                    default=self._custom_names.get(service["key"], ""),
                ): str
            }),
            description_placeholders={"service_name": service["name"]},
        )
