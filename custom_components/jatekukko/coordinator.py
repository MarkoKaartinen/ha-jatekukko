"""Coordinator for Jätekukko data."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import JatekukkoApi, JatekukkoError
from .const import DOMAIN


class JatekukkoDataUpdateCoordinator(DataUpdateCoordinator[list[dict[str, Any]]]):
    """Fetch Jätekukko calendar data periodically."""

    def __init__(self, hass: HomeAssistant, api: JatekukkoApi, update_interval_hours: int) -> None:
        super().__init__(
            hass,
            logger=logging.getLogger(__name__),
            name=DOMAIN,
            update_interval=timedelta(hours=update_interval_hours),
        )
        self.api = api

    async def _async_update_data(self) -> list[dict[str, Any]]:
        try:
            return await self.api.async_get_services()
        except JatekukkoError as err:
            raise UpdateFailed(str(err)) from err
