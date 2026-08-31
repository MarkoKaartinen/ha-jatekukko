"""Client for the Jätekukko e-services API."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta, tzinfo
from typing import Any

from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import API_URL, TENANT_ID


class JatekukkoError(Exception):
    """Base Jätekukko error."""


class JatekukkoAuthError(JatekukkoError):
    """Authentication failed."""


class JatekukkoApi:
    """Minimal, read-only client used by the calendar integration."""

    def __init__(self, hass: HomeAssistant, username: str, password: str) -> None:
        self._session = async_get_clientsession(hass)
        self._timezone: tzinfo = dt_util.get_time_zone(hass.config.time_zone) or UTC
        self._username = username
        self._password = password
        self._token: str | None = None
        self._expires_at: datetime | None = None

    @staticmethod
    def _items(value: Any) -> list[dict[str, Any]]:
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            for key in ("items", "data", "results"):
                if isinstance(value.get(key), list):
                    return [item for item in value[key] if isinstance(item, dict)]
        return []

    async def _request(self, method: str, path: str, *, authenticated: bool = True) -> Any:
        headers = {
            "Content-Type": "application/json;charset=utf-8",
            "Accept-Language": "fi-FI",
            "Tenant-Id": TENANT_ID,
        }
        if authenticated:
            await self._async_ensure_token()
            headers["Authorization"] = f"Vingo-e-services {self._token}"
        try:
            async with self._session.request(method, f"{API_URL}/{path}", headers=headers) as response:
                if response.status in (401, 403):
                    raise JatekukkoAuthError("Login to Jätekukko failed")
                if response.status >= 400:
                    raise JatekukkoError(f"Jätekukko returned HTTP {response.status}")
                return await response.json(content_type=None)
        except ClientError as err:
            raise JatekukkoError("Unable to connect to Jätekukko") from err

    async def async_login(self) -> None:
        """Log in with username and password."""
        headers = {
            "Content-Type": "application/json;charset=utf-8",
            "Accept-Language": "fi-FI",
            "Tenant-Id": TENANT_ID,
        }
        try:
            async with self._session.post(
                f"{API_URL}/Users/login",
                headers=headers,
                json={"userName": self._username, "password": self._password},
            ) as response:
                if response.status in (401, 403):
                    raise JatekukkoAuthError("Invalid username or password")
                if response.status >= 400:
                    raise JatekukkoError(f"Jätekukko returned HTTP {response.status}")
                payload = await response.json(content_type=None)
        except ClientError as err:
            raise JatekukkoError("Unable to connect to Jätekukko") from err

        token = payload.get("token") if isinstance(payload, dict) else None
        if not token:
            raise JatekukkoAuthError("Jätekukko did not return a session token")
        self._token = token
        expires_at = payload.get("expiresAt")
        self._expires_at = dt_util.parse_datetime(expires_at) if expires_at else None
        if self._expires_at and self._expires_at.tzinfo is None:
            self._expires_at = self._expires_at.replace(tzinfo=UTC)

    async def _async_ensure_token(self) -> None:
        """Log in or refresh the short-lived session token."""
        if self._token is None:
            await self.async_login()
            return
        if self._expires_at is None or self._expires_at > dt_util.utcnow() + timedelta(minutes=5):
            return
        headers = {
            "Content-Type": "application/json;charset=utf-8",
            "Accept-Language": "fi-FI",
            "Tenant-Id": TENANT_ID,
            "Authorization": f"Vingo-e-services {self._token}",
        }
        try:
            async with self._session.post(
                f"{API_URL}/Users/refresh-login", headers=headers
            ) as response:
                if response.status in (401, 403):
                    await self.async_login()
                    return
                if response.status >= 400:
                    raise JatekukkoError(f"Jätekukko returned HTTP {response.status}")
                payload = await response.json(content_type=None)
        except ClientError as err:
            raise JatekukkoError("Unable to connect to Jätekukko") from err
        token = payload.get("token") if isinstance(payload, dict) else None
        if not token:
            await self.async_login()
            return
        self._token = token
        expires_at = payload.get("expiresAt")
        self._expires_at = dt_util.parse_datetime(expires_at) if expires_at else None
        if self._expires_at and self._expires_at.tzinfo is None:
            self._expires_at = self._expires_at.replace(tzinfo=UTC)

    @staticmethod
    def _service_key(service: dict[str, Any]) -> str:
        return f"{service['customerId']}:{service['position']}"

    def _date_values(self, value: Any) -> Iterable[date]:
        """Extract API date values in the configured Home Assistant timezone."""
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                if parsed.tzinfo is not None:
                    parsed = parsed.astimezone(self._timezone)
                yield parsed.date()
            except ValueError:
                return
        elif isinstance(value, list):
            for item in value:
                yield from self._date_values(item)
        elif isinstance(value, dict):
            for item in value.values():
                yield from self._date_values(item)

    def _all_emptying_dates(self, payload: Any) -> list[date]:
        """Extract only allEmptyings, excluding unrelated start/end dates."""
        values: list[date] = []
        if isinstance(payload, list):
            for item in payload:
                values.extend(self._all_emptying_dates(item))
        elif isinstance(payload, dict):
            for key, item in payload.items():
                if key.lower() == "allemptyings":
                    values.extend(self._date_values(item))
                else:
                    values.extend(self._all_emptying_dates(item))
        return sorted(set(values))

    async def async_get_services(self) -> list[dict[str, Any]]:
        """Return active waste-emptying services with future calendar dates."""
        locations = self._items(await self._request("GET", "Customers/emptying-infos"))
        services: list[dict[str, Any]] = []
        for location in locations:
            customer_id = location.get("id")
            if not customer_id:
                continue
            contracts = self._items(
                await self._request("GET", f"Customers/emptying-infos/{customer_id}/contracts")
            )
            for contract in contracts:
                # Fees do not have a next emptying; only actual emptying services become calendars.
                if not contract.get("nextEmptying") or contract.get("position") is None:
                    continue
                service = {**contract, "customerId": contract.get("customerId", customer_id)}
                detail = await self._request(
                    "GET", f"Customers/contracts/{service['customerId']}/{service['position']}"
                )
                dates = self._all_emptying_dates(detail)
                if not dates:
                    dates = list(self._date_values(service["nextEmptying"]))
                services.append({
                    "key": self._service_key(service),
                    "name": service.get("name") or "Emptying",
                    "next_emptying": service["nextEmptying"],
                    "dates": dates,
                    "shared_container": bool(service.get("sharedContainer")),
                })
        return services
