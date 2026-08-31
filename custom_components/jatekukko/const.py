"""Constants for Jätekukko."""

from homeassistant.const import Platform

DOMAIN = "jatekukko"
PLATFORMS: list[Platform] = [Platform.CALENDAR]

CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_UPDATE_INTERVAL_HOURS = "update_interval_hours"

API_URL = "https://asiointi.jatekukko.fi/api/customers"
TENANT_ID = "0431f4d4-5592-49c9-bcc8-51a6965b6851"
DEFAULT_UPDATE_INTERVAL_HOURS = 6
