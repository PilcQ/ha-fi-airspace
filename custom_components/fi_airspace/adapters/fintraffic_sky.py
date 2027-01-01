"""Fintraffic Sky: the drone flights its public map shows without logging in.

This is the request the map at sky.fintraffic.fi makes itself, not a published
API: it can change or close without notice. The page gives every visitor an
anti-forgery token and cookies, which the request needs. All locations share
one client, so the whole country is fetched once per cycle.
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
import re
from typing import TYPE_CHECKING

from ..const import DOMAIN, DRONE_FLIGHT_INTERVAL
from ..drone_flights import DroneFlight, parse_flights
from . import REQUEST_TIMEOUT

if TYPE_CHECKING:
    from aiohttp import ClientSession
    from homeassistant.core import HomeAssistant

# The whole round: the page and three days.
ROUND_TIMEOUT = 60

PAGE_URL = "https://sky.fintraffic.fi/"
FLIGHTS_URL = f"{PAGE_URL}drone/flights"
_TOKEN = re.compile(rb'name="__RequestVerificationToken"[^>]*?value="([^"]+)"')


class SkyError(ValueError):
    """The page or the answer was not what the map gets."""


def find_token(page: bytes) -> str:
    match = _TOKEN.search(page)
    if match is None:
        raise SkyError("no token on the page")
    return match[1].decode("ascii")


class SkyClient:
    def __init__(self, hass: HomeAssistant, session: ClientSession) -> None:
        self.hass = hass
        self.session = session
        self._headers: dict[str, str] | None = None
        self._flights: list[DroneFlight] = []
        self._fetched: datetime | None = None
        self._failures = 0
        self._lock = asyncio.Lock()

    @classmethod
    def get(cls, hass: HomeAssistant, session: ClientSession) -> SkyClient:
        data = hass.data.setdefault(DOMAIN, {})
        if "sky" not in data:
            data["sky"] = cls(hass, session)
        return data["sky"]

    async def async_flights(self, now: datetime) -> list[DroneFlight]:
        """Every announced flight in Finland, fetched at most once per cycle."""
        failures = self._failures
        async with self._lock:
            if self._failures != failures:
                # It failed for another location while this one waited: not again at once.
                raise SkyError("failed for another location just now")
            # A little slack, so that locations on the same cycle share one fetch.
            if self._fetched and now - self._fetched < DRONE_FLIGHT_INTERVAL - timedelta(seconds=30):
                return self._flights
            flights: dict[str, DroneFlight] = {}
            try:
                async with asyncio.timeout(ROUND_TIMEOUT):
                    # Yesterday's too: a flight can run past midnight.
                    for offset in (-1, 0, 1):
                        for flight in await self._async_day(now.date() + timedelta(days=offset)):
                            flights[flight.id] = flight
            except Exception:
                self._failures += 1
                raise
            self._flights, self._fetched = list(flights.values()), now
            return self._flights

    async def _async_day(self, day: date) -> list[DroneFlight]:
        kept = self._headers is not None
        raw = await self._async_post(day)
        if raw is None and kept:
            # The token kept from an earlier cycle has expired: take a new one, once.
            self._headers = None
            raw = await self._async_post(day)
        if raw is None:
            self._headers = None
            raise SkyError("request refused")
        return await self.hass.async_add_executor_job(parse_flights, raw)

    async def _async_post(self, day: date) -> bytes | None:
        """One day's flights, or None when the token was refused."""
        if self._headers is None:
            self._headers = await self._async_headers()
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with self.session.post(
                FLIGHTS_URL,
                json={"date": day.strftime("%m/%d/%Y")},
                headers=self._headers,
                # A refused request is sent on to the login page.
                allow_redirects=False,
            ) as response:
                if response.status in (302, 400, 401, 403):
                    return None
                response.raise_for_status()
                return await response.read()

    async def _async_headers(self) -> dict[str, str]:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with self.session.get(PAGE_URL) as response:
                response.raise_for_status()
                page = await response.read()
                cookies = "; ".join(f"{name}={morsel.value}" for name, morsel in response.cookies.items())
        token = await self.hass.async_add_executor_job(find_token, page)
        return {"RequestVerificationToken": token, "X-Requested-With": "XMLHttpRequest", "Cookie": cookies}
