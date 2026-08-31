"""Jätekukko integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .api import JatekukkoApi
from .const import (
    CONF_PASSWORD,
    CONF_UPDATE_INTERVAL_HOURS,
    CONF_USERNAME,
    DEFAULT_UPDATE_INTERVAL_HOURS,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import JatekukkoDataUpdateCoordinator

type JatekukkoConfigEntry = ConfigEntry[JatekukkoDataUpdateCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: JatekukkoConfigEntry) -> bool:
    """Set up Jätekukko from a config entry."""
    api = JatekukkoApi(hass, entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
    coordinator = JatekukkoDataUpdateCoordinator(
        hass,
        api,
        entry.options.get(CONF_UPDATE_INTERVAL_HOURS, DEFAULT_UPDATE_INTERVAL_HOURS),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: JatekukkoConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
