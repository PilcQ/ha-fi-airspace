"""Source adapters: each fetches one source and returns zones in the shared shape."""

from __future__ import annotations

from abc import ABC, abstractmethod
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from ..models import AirspaceZone, NotamMessage

if TYPE_CHECKING:
    from aiohttp import ClientSession
    from homeassistant.core import HomeAssistant

REQUEST_TIMEOUT = 30


@dataclass(slots=True)
class AdapterResult:
    zones: list[AirspaceZone] = field(default_factory=list)
    notams: list[NotamMessage] = field(default_factory=list)
    fetched: datetime | None = None
    # Things the adapter saw but could not use, for diagnostics.
    skipped: list[str] = field(default_factory=list)


class BaseAirspaceAdapter(ABC):
    """One source. Subclasses keep their own HTTP validators (ETag, Last-Modified)."""

    key: str
    interval: timedelta

    def __init__(self, hass: HomeAssistant, session: ClientSession) -> None:
        self.hass = hass
        self.session = session
        self.etag: str | None = None
        self.last_modified: str | None = None
        self.last: AdapterResult | None = None

    async def get(self, url: str) -> bytes | None:
        """A conditional GET. None when the page has not changed since the last read.

        The bytes are decoded in the executor together with the parsing.
        """
        headers = {}
        if self.etag:
            headers["If-None-Match"] = self.etag
        if self.last_modified:
            headers["If-Modified-Since"] = self.last_modified
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with self.session.get(url, headers=headers) as response:
                if response.status == 304:
                    return None
                response.raise_for_status()
                body = await response.read()
                # Only now: a body that failed to arrive must be asked for again.
                self.etag = response.headers.get("ETag")
                self.last_modified = response.headers.get("Last-Modified")
                return body

    @abstractmethod
    async def async_fetch(self) -> AdapterResult:
        """Fetch and normalise. Raise on failure; the coordinator keeps the last result."""
