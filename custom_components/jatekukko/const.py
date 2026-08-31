"""Constants for Jätekukko."""

from homeassistant.const import Platform

DOMAIN = "jatekukko"
PLATFORMS: list[Platform] = [Platform.CALENDAR]

CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_UPDATE_INTERVAL_HOURS = "update_interval_hours"
CONF_CALENDAR_NAMES = "calendar_names"

API_URL = "https://asiointi.jatekukko.fi/api/customers"
TENANT_ID = "0431f4d4-5592-49c9-bcc8-51a6965b6851"
DEFAULT_UPDATE_INTERVAL_HOURS = 6


def calendar_translation_key(service_name: str) -> str:
    """Return the translation key for a waste-emptying calendar."""
    normalized_name = service_name.lower()
    if "bio" in normalized_name:
        return "bio_waste_emptying"
    if "sekajäte" in normalized_name:
        return "mixed_waste_emptying"
    return "waste_emptying"
