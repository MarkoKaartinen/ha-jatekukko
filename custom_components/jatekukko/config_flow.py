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
from homeassistant.helpers.translation import async_get_translations

from .api import JatekukkoApi, JatekukkoAuthError, JatekukkoError
from .const import (
    CONF_CALENDAR_NAMES,
    CONF_PASSWORD,
    CONF_UPDATE_INTERVAL_HOURS,
    CONF_USERNAME,
    DEFAULT_UPDATE_INTERVAL_HOURS,
    DOMAIN,
    calendar_translation_key,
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
        """Configure the update interval and calendar names in one form."""
        services = self._services
        default_names = await self._default_calendar_names(services)
        field_services = self._field_services(services)
        if user_input is not None:
            options = dict(self.config_entry.options)
            options[CONF_UPDATE_INTERVAL_HOURS] = user_input[CONF_UPDATE_INTERVAL_HOURS]
            custom_names: dict[str, str] = {}
            for field_name, service in field_services.items():
                selected_name = user_input[field_name].strip()
                if selected_name and selected_name != default_names[service["key"]]:
                    custom_names[service["key"]] = selected_name
            options[CONF_CALENDAR_NAMES] = custom_names
            return self.async_create_entry(title="", data=options)

        custom_names = self.config_entry.options.get(CONF_CALENDAR_NAMES, {})
        schema: dict[Any, Any] = {
            vol.Required(
                CONF_UPDATE_INTERVAL_HOURS,
                default=str(
                    self.config_entry.options.get(
                        CONF_UPDATE_INTERVAL_HOURS, DEFAULT_UPDATE_INTERVAL_HOURS
                    )
                ),
            ): vol.All(UPDATE_INTERVAL_SELECTOR, vol.Coerce(int))
        }
        for field_name, service in field_services.items():
            schema[vol.Required(
                field_name,
                default=custom_names.get(service["key"], default_names[service["key"]]),
            )] = str
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(schema),
        )

    @property
    def _services(self) -> list[dict[str, Any]]:
        """Return the services detected for this config entry."""
        runtime_data = self.config_entry.runtime_data
        return runtime_data.data if runtime_data is not None else []

    @staticmethod
    def _field_services(services: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """Map readable, unique form labels to services."""
        field_services: dict[str, dict[str, Any]] = {}
        for index, service in enumerate(services, start=1):
            field_name = service["name"]
            if field_name in field_services:
                field_name = f"{field_name} ({index})"
            field_services[field_name] = service
        return field_services

    async def _default_calendar_names(
        self, services: list[dict[str, Any]]
    ) -> dict[str, str]:
        """Return localized default names for all detected services."""
        translations = await async_get_translations(
            self.hass, self.hass.config.language, "entity", {DOMAIN}
        )
        names: dict[str, str] = {}
        for service in services:
            translation_key = calendar_translation_key(service["name"])
            name = translations.get(
                f"component.{DOMAIN}.entity.calendar.{translation_key}.name",
                service["name"],
            )
            names[service["key"]] = name.format(service_name=service["name"])
        return names
