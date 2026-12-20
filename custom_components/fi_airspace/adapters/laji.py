"""laji.fi data warehouse: bird observations within a box around the location.

Needs a free access token from https://api.laji.fi (POST /api-user sends it by
e-mail). The data is mostly CC BY 4.0 or CC BY-NC 4.0 and is credited to
laji.fi / Finnish Biodiversity Information Facility.
"""

from __future__ import annotations

import asyncio
import math
from typing import TYPE_CHECKING

from ..birds import BIRDS_GROUP, MAX_ACCURACY_M, SELECTED_FIELDS
from . import REQUEST_TIMEOUT

if TYPE_CHECKING:
    from aiohttp import ClientSession

LAJI_API = "https://api.laji.fi"
UNITS_URL = f"{LAJI_API}/warehouse/query/unit/list"
USER_URL = f"{LAJI_API}/api-user"
PAGE_SIZE = 500


class LajiAuthError(Exception):
    """The access token was refused."""


def bounding_box(center: tuple[float, float], radius_km: float) -> str:
    """latMin:latMax:lonMin:lonMax:WGS84 around the circle, rounded outwards to 3 decimals."""
    lat, lon = center
    dlat = radius_km / 111.32
    dlon = radius_km / (111.32 * max(0.01, math.cos(math.radians(lat))))
    lo = lambda v: math.floor(v * 1000) / 1000  # noqa: E731
    hi = lambda v: math.ceil(v * 1000) / 1000  # noqa: E731
    return f"{lo(lat - dlat)}:{hi(lat + dlat)}:{lo(lon - dlon)}:{hi(lon + dlon)}:WGS84"


def query(center: tuple[float, float], radius_km: float, days: int) -> dict[str, str]:
    return {
        "informalTaxonGroupId": BIRDS_GROUP,
        "wgs84CenterPoint": bounding_box(center, radius_km),
        "time": f"-{days - 1}/0" if days > 1 else "0/0",
        "coordinateAccuracyMax": str(MAX_ACCURACY_M),
        "selected": ",".join(SELECTED_FIELDS),
        "orderBy": "gathering.eventDate.begin DESC",
        "pageSize": str(PAGE_SIZE),
    }


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


async def fetch_observations(
    session: ClientSession, token: str, center: tuple[float, float], radius_km: float, days: int
) -> bytes:
    """The raw response; it is decoded in the executor."""
    async with asyncio.timeout(REQUEST_TIMEOUT):
        async with session.get(UNITS_URL, params=query(center, radius_km, days), headers=_headers(token)) as response:
            if response.status in (401, 403):
                raise LajiAuthError
            response.raise_for_status()
            return await response.read()


async def check_token(session: ClientSession, token: str) -> bool:
    """True when laji.fi knows the token. Sends no location."""
    async with asyncio.timeout(REQUEST_TIMEOUT):
        async with session.get(USER_URL, params={"accessToken": token}, headers=_headers(token)) as response:
            if response.status in (400, 401, 403, 404):
                return False
            response.raise_for_status()
            return True
