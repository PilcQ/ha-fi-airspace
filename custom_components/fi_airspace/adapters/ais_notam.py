"""Fintraffic ANS (AIS Finland): NOTAM-activated P, R and D areas and the standing areas of ENR 5.1.

The parsing of the bulletin, ENR 5.1 and the AIP supplements is vendored from
jesmak/finnish_airspace (MIT) in the ais package. This module fetches the pages,
keeps what was read, and turns the result into AirspaceZone and NotamMessage.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
import logging
import re
from typing import Any

from ..geo import FEET
from ..models import (
    SURFACE,
    UNLIMITED,
    AirspaceZone,
    Altitude,
    NotamMessage,
    Restriction,
    TimeWindow,
    VerticalReference,
    ZoneType,
)
from . import REQUEST_TIMEOUT, AdapterResult, BaseAirspaceAdapter
from .ais.aip import ALWAYS, Area, parse_enr_5_1, parse_supplement
from .ais.bulletin import AreaType, Bulletin, Kind, Supplement, parse_bulletin
from .ais.feed import AHEAD, Airspace, Item, Standing, airspace, period
from .ais.polling import (
    BULLETIN_URL,
    ENR_5_1_POLL,
    ENR_5_1_URL,
    SUPPLEMENT_KEPT,
    SUPPLEMENT_URL,
    last_modified,
)

_LOGGER = logging.getLogger(__name__)

SOURCE = "ais"
PARALLEL_REQUESTS = 4

ZONE_TYPES = {
    AreaType.PROHIBITED: ZoneType.PROHIBITED,
    AreaType.RESTRICTED: ZoneType.RESTRICTED,
    AreaType.DANGER: ZoneType.DANGER,
}
RESTRICTIONS = {
    AreaType.PROHIBITED: Restriction.PROHIBITED,
    AreaType.RESTRICTED: Restriction.AUTHORISATION,
    AreaType.DANGER: Restriction.INFO,
}
_FL = re.compile(r"FL ?(\d+)", re.I)
_ALT = re.compile(r"(\d+) ?(ft|m) ?(AGL|A?MSL)", re.I)


def parse_height(text: str | None, default: Altitude) -> Altitude:
    """ "FL 70", "1600 ft MSL", "500 ft AGL", "SFC", "GND", "UNL" as Altitude."""
    if not text:
        return default
    text = text.strip().upper()
    if text in ("SFC", "GND"):
        return SURFACE
    if text == "UNL":
        return UNLIMITED
    if m := _FL.fullmatch(text):
        return Altitude(int(m[1]) * 100 * FEET, VerticalReference.FL)
    if m := _ALT.fullmatch(text):
        metres = int(m[1]) * (FEET if m[2].upper() == "FT" else 1)
        return Altitude(metres, VerticalReference.AGL if m[3].upper() == "AGL" else VerticalReference.AMSL)
    return default


def _limits(item: Item) -> tuple[Altitude, Altitude]:
    """The widest limits over the item's NOTAMs: the lowest floor and the highest ceiling."""
    lowers = [parse_height(a.lower, SURFACE) for a in item.activations]
    uppers = [parse_height(a.upper, UNLIMITED) for a in item.activations]
    lower = min(lowers, key=lambda h: h.metres, default=SURFACE)
    upper = max(uppers, key=lambda h: h.metres, default=UNLIMITED)
    return lower, upper


def item_zone(item: Item, now: datetime) -> AirspaceZone:
    never = now + timedelta(days=36500)
    windows = [
        TimeWindow(start, None if end == never else end)
        for a in item.activations
        for start, end in (a.windows or [period(a.notam, never)])
        if end > now
    ]
    lower, upper = _limits(item)
    codes = ", ".join(item.codes)
    name = ", ".join(item.names) or codes or item.activations[0].notam.id
    return AirspaceZone(
        id=item.key,
        name=name,
        zone_type=ZONE_TYPES[item.area_type],
        restriction=RESTRICTIONS[item.area_type],
        source=SOURCE,
        rings=[list(r) for r in item.rings],
        lower=lower,
        upper=upper,
        windows=windows,
        reason=["NEW_AREA"] if item.new_area else [],
        message=item.activations[0].notam.text,
        notam_ids=[a.notam.id for a in item.activations],
    )


def standing_zone(standing: Standing) -> AirspaceZone:
    area = standing.area
    return AirspaceZone(
        id=f"enr:{area.code}",
        name=area.name or area.code,
        zone_type=ZONE_TYPES[standing.area_type],
        restriction=RESTRICTIONS[standing.area_type],
        source=SOURCE,
        rings=[list(area.ring)],
        lower=parse_height(area.lower, SURFACE),
        upper=parse_height(area.upper, UNLIMITED),
        # A fixed schedule of its own is kept as text; the area is treated as in force, the safe side.
        windows=[],
        message=None if area.activity == ALWAYS else area.activity,
    )


def to_result(result: Airspace, now: datetime) -> AdapterResult:
    """The vendored Airspace as zones and NOTAMs: items in force or starting within a day, with a shape."""
    out = AdapterResult(fetched=now)
    notams: dict[str, NotamMessage] = {}
    for item in result.items:
        if not item.in_feed:
            if not item.rings:
                out.skipped.append(f"{item.key}: no shape ({', '.join(item.missing)})")
            continue
        out.zones.append(item_zone(item, now))
        for a in item.activations:
            n = a.notam
            notams[n.id] = NotamMessage(
                id=n.id, text=n.text, start=n.start, end=n.end, estimated=n.estimated, schedule=n.schedule
            )
    out.zones.extend(standing_zone(s) for s in result.standing)
    out.notams = list(notams.values())
    out.skipped.extend(f"enr:{code}: follows a border stretch not bundled" for code in result.standing_incomplete)
    out.skipped.extend(f"failed: {text[:80]}" for text in result.failed)
    return out


def build(
    bulletin: Bulletin, enr: dict[str, Area], supplements: dict[Supplement, dict[str, Area]], home, now
) -> AdapterResult:
    """Geometry and grouping take tens of milliseconds: run in an executor thread."""
    return to_result(airspace(bulletin, enr, supplements, home, now), now)


def _read_bulletin(page: bytes) -> Bulletin:
    return parse_bulletin(page.decode("iso-8859-1"))


def _read_enr(page: bytes) -> dict[str, Area]:
    return parse_enr_5_1(page.decode("utf-8"))


class AisNotamAdapter(BaseAirspaceAdapter):
    """Reads the bulletin each poll (conditional GET), ENR 5.1 daily and each named supplement once."""

    key = SOURCE
    interval = timedelta(minutes=15)

    def __init__(self, hass, session, home: tuple[float, float]) -> None:
        super().__init__(hass, session)
        self.home = home
        self.bulletin: Bulletin | None = None
        self._bulletin_modified: datetime | None = None
        self.enr: dict[str, Area] = {}
        self._enr_checked: datetime | None = None
        self.supplements: dict[Supplement, dict[str, Area]] = {}
        self._supplements_named: dict[Supplement, datetime] = {}
        self.warnings: list[str] = []

    async def async_fetch(self) -> AdapterResult:
        now = datetime.now(UTC)
        self.warnings = []
        bulletin = await self._fetch_bulletin()
        await self._refresh_aip(bulletin, now)
        self.last = await self.hass.async_add_executor_job(build, bulletin, self.enr, self.supplements, self.home, now)
        self.last.skipped.extend(self.warnings)
        return self.last

    async def _fetch_bulletin(self) -> Bulletin:
        page = await self.get(BULLETIN_URL)
        if page is None and self.bulletin is not None:
            return self.bulletin
        if page is None:
            self.etag = self.last_modified = None
            page = await self.get(BULLETIN_URL)
        modified = last_modified(self.last_modified)
        # A CDN node still behind can answer with an older page; keep the newer one read before.
        if self.bulletin and self._bulletin_modified and modified and modified < self._bulletin_modified:
            return self.bulletin
        bulletin = await self.hass.async_add_executor_job(_read_bulletin, page)
        self.bulletin, self._bulletin_modified = bulletin, modified
        return bulletin

    async def _plain_get(self, url: str) -> bytes:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with self.session.get(url) as response:
                response.raise_for_status()
                return await response.read()

    async def _get_all(self, urls: list[str]) -> list[bytes | Exception]:
        """Every page or its error, in one timeout altogether: a slow server costs the same for one as for twenty."""
        gate = asyncio.Semaphore(PARALLEL_REQUESTS)

        async def get(url: str) -> bytes | Exception:
            try:
                async with asyncio.timeout(REQUEST_TIMEOUT), gate:
                    return await self._plain_get(url)
            except Exception as err:
                return err

        return list(await asyncio.gather(*(get(url) for url in urls)))

    async def _parse(self, parser: Callable[[bytes], dict[str, Area]], page: bytes | Exception) -> dict[str, Area]:
        if isinstance(page, Exception):
            raise page
        return await self.hass.async_add_executor_job(parser, page)

    async def _refresh_aip(self, bulletin: Bulletin, now: datetime) -> None:
        """ENR 5.1 and the supplements not read yet: fetched side by side, parsed one at a time."""
        named = {n.supplement for n in bulletin.notams if n.kind == Kind.ACTIVATION and n.supplement}
        new = [sup for sup in named if sup not in self.supplements]
        urls = [SUPPLEMENT_URL.format(year=sup.year, airac="A_" if sup.airac else "", number=sup.number) for sup in new]
        enr_due = not (self.enr and self._enr_checked and now - self._enr_checked < ENR_5_1_POLL)
        pages = await self._get_all([ENR_5_1_URL, *urls] if enr_due else urls)
        if enr_due:
            try:
                self.enr = await self._parse(_read_enr, pages.pop(0))
                self._enr_checked = now
            except Exception as err:  # keep the areas read before on any failure
                self.warnings.append(f"ENR 5.1: {type(err).__name__}")
        for sup, pdf in zip(new, pages, strict=True):
            try:
                self.supplements[sup] = await self._parse(parse_supplement, pdf)
            except Exception as err:  # try again at the next poll
                self.warnings.append(f"AIP SUP {sup.number:03d}/{sup.year}: {type(err).__name__}")
        for sup in named:
            self._supplements_named[sup] = now
        for sup, last in list(self._supplements_named.items()):
            if now - last > SUPPLEMENT_KEPT:
                del self._supplements_named[sup]
                self.supplements.pop(sup, None)

    # ---- persistence, so a day ais.fi's AIP is down does not empty the map ----

    def as_dict(self) -> dict[str, Any]:
        return {
            "enr_checked": self._enr_checked.isoformat() if self._enr_checked else None,
            "enr": {code: area.as_dict() for code, area in self.enr.items()},
            "supplements": [
                {
                    "number": s.number,
                    "year": s.year,
                    "airac": s.airac,
                    "named": self._supplements_named.get(s, datetime.now(UTC)).isoformat(),
                    "areas": {code: area.as_dict() for code, area in areas.items()},
                }
                for s, areas in self.supplements.items()
            ],
        }

    def load_dict(self, data: dict[str, Any]) -> None:
        self.enr = {code: Area.from_dict(a) for code, a in data.get("enr", {}).items()}
        checked = data.get("enr_checked")
        self._enr_checked = datetime.fromisoformat(checked) if checked else None
        for s in data.get("supplements", []):
            sup = Supplement(s["number"], s["year"], s["airac"])
            self.supplements[sup] = {code: Area.from_dict(a) for code, a in s["areas"].items()}
            self._supplements_named[sup] = datetime.fromisoformat(s["named"])


__all__ = ["AHEAD", "AisNotamAdapter", "build", "parse_height", "to_result"]
