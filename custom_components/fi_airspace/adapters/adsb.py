"""ADS-B sources: adsb.fi open data or a local receiver, and routes from the VRS standing data.

adsb.fi open data is for personal, non-commercial use, at most one request a
second, and asks to be credited with a link (https://adsb.fi). All locations
share one limiter so several entries never exceed it. It still answers 429 now
and then to requests well within the limit, so a rejected request is tried once
more on the next free turn.

Routes come from Virtual Radar Server's standing data (CC0) on GitHub: one CSV
per airline code and one per two-letter airport prefix, cached for a day.
"""

from __future__ import annotations

import asyncio
from http import HTTPStatus
import logging
import math
import time
from typing import TYPE_CHECKING

from aiohttp import ClientResponseError

from ..aircraft import Airport, Route, normalise_callsign, parse_airports, parse_routes, plausible
from . import REQUEST_TIMEOUT

if TYPE_CHECKING:
    from aiohttp import ClientSession
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

ADSBFI_URL = "https://opendata.adsb.fi/api/v3/lat/{lat:.4f}/lon/{lon:.4f}/dist/{dist}"
ADSBFI_MAX_NM = 250
# Locations take turns this far apart; five of them fit in one 15 second update interval.
ADSBFI_SPACING_S = 3.0
# Positions are old news after this; the next update asks again.
AIRCRAFT_TIMEOUT = 10
STANDING_DATA = "https://raw.githubusercontent.com/vradarserver/standing-data/main"
CACHE_S = 24 * 3600
# New route lookups per update, so a busy sky does not fetch dozens of files at once.
ROUTE_LOOKUPS_PER_UPDATE = 4
# After a failure no location asks for routes until this has passed.
ROUTE_PAUSE_S = 120


def nautical_miles(km: float) -> int:
    return max(1, min(ADSBFI_MAX_NM, math.ceil(km / 1.852)))


class AdsbFiLimiter:
    """One request at a time, ADSBFI_SPACING_S apart, for the whole Home Assistant."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._last = 0.0

    async def wait(self) -> None:
        async with self._lock:
            delay = self._last + ADSBFI_SPACING_S - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            self._last = time.monotonic()


async def _get_bytes(session: ClientSession, url: str) -> bytes:
    """The raw response; it is decoded in the executor with the rest of the parsing."""
    async with asyncio.timeout(AIRCRAFT_TIMEOUT):
        async with session.get(url, headers={"Accept": "application/json"}) as response:
            response.raise_for_status()
            return await response.read()


async def fetch_adsbfi(
    session: ClientSession, limiter: AdsbFiLimiter, center: tuple[float, float], radius_km: float
) -> bytes:
    url = ADSBFI_URL.format(lat=center[0], lon=center[1], dist=nautical_miles(radius_km))
    await limiter.wait()
    try:
        return await _get_bytes(session, url)
    except ClientResponseError as err:
        if err.status != HTTPStatus.TOO_MANY_REQUESTS:
            raise
        _LOGGER.debug("adsb.fi rejected a request, trying once more")
    await limiter.wait()
    return await _get_bytes(session, url)


async def fetch_receiver(session: ClientSession, url: str) -> bytes:
    return await _get_bytes(session, url)


class RouteLookup:
    """Callsign → route, from cached standing data files."""

    def __init__(self, hass: HomeAssistant, session: ClientSession) -> None:
        self.hass = hass
        self.session = session
        self._routes: dict[str, tuple[float, dict[str, str] | None]] = {}
        self._airports: dict[str, tuple[float, dict[str, Airport] | None]] = {}
        self._lock = asyncio.Lock()
        self.errors = 0
        self._paused_until = 0.0

    @property
    def paused(self) -> bool:
        return time.monotonic() < self._paused_until

    def pause(self) -> None:
        self.errors += 1
        self._paused_until = time.monotonic() + ROUTE_PAUSE_S

    async def _file(self, path: str) -> bytes | None:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with self.session.get(f"{STANDING_DATA}/{path}") as response:
                if response.status == 404:
                    return None
                response.raise_for_status()
                return await response.read()

    async def _route_file(self, code: str, number: str) -> dict[str, str] | None:
        """<code>-all.csv, or <code>-<digit>.csv for airlines with more than 10,000 routes."""
        now = time.monotonic()
        for name in (f"{code}-all", f"{code}-{number[0]}"):
            cached = self._routes.get(name)
            if cached and now - cached[0] < CACHE_S:
                if cached[1] is not None:
                    return cached[1]
                continue
            text = await self._file(f"routes/schema-01/{code[0]}/{name}.csv")
            routes = await self.hass.async_add_executor_job(parse_routes, text) if text else None
            self._routes[name] = (now, routes)
            if routes is not None:
                return routes
        return None

    async def _airport(self, code: str) -> Airport | None:
        prefix = code[:2]
        now = time.monotonic()
        cached = self._airports.get(prefix)
        if not cached or now - cached[0] >= CACHE_S:
            text = await self._file(f"airports/schema-01/{code[0]}/{prefix}.csv")
            airports = await self.hass.async_add_executor_job(parse_airports, text) if text else None
            cached = (now, airports)
            self._airports[prefix] = cached
        return cached[1].get(code) if cached[1] else None

    async def lookup(self, callsign: str, position: tuple[float, float]) -> Route | None:
        """The route, if it is known and the aircraft could be flying it."""
        parts = normalise_callsign(callsign)
        if parts is None:
            return None
        code, number = parts
        async with self._lock:
            routes = await self._route_file(code, number)
            codes = (routes or {}).get(code + number)
            if not codes:
                return None
            airports = [await self._airport(c) for c in codes.split("-")]
        if any(a is None for a in airports) or len(airports) < 2:
            return None
        route = Route(callsign=code + number, airports=tuple(a for a in airports if a))
        return route if plausible(route, position) else None
