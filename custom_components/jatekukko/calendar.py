"""Calendar entities for Jätekukko emptying services."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_CALENDAR_NAMES
from .coordinator import JatekukkoDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[JatekukkoDataUpdateCoordinator],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one calendar per waste-emptying service."""
    custom_names = entry.options.get(CONF_CALENDAR_NAMES, {})
    async_add_entities(
        JatekukkoCalendar(
            entry.entry_id,
            entry.runtime_data,
            service,
            custom_names.get(service["key"]),
        )
        for service in entry.runtime_data.data
    )


def _calendar_translation_key(service_name: str) -> str:
    """Return the translation key for a known waste service."""
    normalized_name = service_name.lower()
    if "bio" in normalized_name:
        return "bio_waste_emptying"
    if "sekajäte" in normalized_name:
        return "mixed_waste_emptying"
    return "waste_emptying"


class JatekukkoCalendar(CoordinatorEntity[JatekukkoDataUpdateCoordinator], CalendarEntity):
    """A read-only calendar for one Jätekukko service."""

    _attr_has_entity_name = True
    _attr_should_poll = True

    def __init__(
        self,
        entry_id: str,
        coordinator: JatekukkoDataUpdateCoordinator,
        service: dict[str, Any],
        custom_name: str | None,
    ) -> None:
        super().__init__(coordinator)
        self._service_key = service["key"]
        self._attr_unique_id = f"{entry_id}_{service['key']}"
        if custom_name:
            self._attr_name = custom_name
        else:
            self._attr_translation_key = _calendar_translation_key(service["name"])
            self._attr_translation_placeholders = {"service_name": service["name"]}
        self._attr_initial_color = "#6aa84f" if "bio" in service["name"].lower() else "#4a86e8"

    @property
    def _service(self) -> dict[str, Any]:
        """Return the latest cached service data."""
        return next(
            (service for service in self.coordinator.data if service["key"] == self._service_key),
            {"name": self.name, "dates": []},
        )

    def _events(self) -> list[CalendarEvent]:
        """Build all-day emptying events from cached dates."""
        return [
            CalendarEvent(
                summary=self.name or self._service["name"],
                start=emptying_date,
                end=emptying_date + timedelta(days=1),
                uid=f"{self.unique_id}_{emptying_date.isoformat()}",
            )
            for emptying_date in self._service["dates"]
        ]

    @property
    def event(self) -> CalendarEvent | None:
        """Return today or the next upcoming event."""
        today = date.today()
        return next((event for event in self._events() if event.start >= today), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return events that overlap the requested time range."""
        start = start_date.date()
        end = end_date.date()
        return [event for event in self._events() if event.end > start and event.start < end]
