"""Traficom's UAS geographical zones (UAS-ilmatilavyöhykkeet), ED-269 JSON.

Published at https://www.traficom.fi/fi/miehittamaton-ilmailu/uas-ilmatilavyohykkeet-koneluettavassa-muodossa
for external service providers and for loading into drones. The file is about
1.7 MB and changes with the AIRAC cycle, so it is read every 6 hours and
parsed in an executor thread.
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
import hashlib
import logging
from typing import Any

from homeassistant.util.json import json_loads

from ..geo import altitude, circle, closed
from ..models import (
    SURFACE,
    UNLIMITED,
    AirspaceZone,
    Restriction,
    TimeWindow,
    ZoneType,
)
from . import AdapterResult, BaseAirspaceAdapter

_LOGGER = logging.getLogger(__name__)

URL = "https://eservices.traficom.fi/Ilmatilasovellus/api/uas-reservations/json?lang=fi"
SOURCE = "traficom_uas"

RESTRICTIONS = {
    "PROHIBITED": Restriction.PROHIBITED,
    "REQ_AUTHORISATION": Restriction.AUTHORISATION,
    "CONDITIONAL": Restriction.CONDITIONAL,
    "NO_RESTRICTION": Restriction.CONDITIONAL,
}
DAYS = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4, "SAT": 5, "SUN": 6}
# How far ahead a weekly schedule is opened into windows.
SCHEDULE_HORIZON = timedelta(days=8)


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def parse_clock(value: str) -> time:
    hours, minutes, *rest = value.rstrip("Z").split(":")
    seconds = int(float(rest[0])) if rest else 0
    return time(int(hours), int(minutes), seconds, tzinfo=UTC)


def windows(applicability: list[dict[str, Any]], now: datetime) -> list[TimeWindow]:
    """The times a zone is in force, opened from its applicability."""
    result: list[TimeWindow] = []
    for item in applicability:
        start = parse_time(item.get("startDateTime")) or now - timedelta(days=1)
        end = parse_time(item.get("endDateTime"))
        schedule = item.get("schedule") or []
        if all(_whole_day(s) for s in schedule):
            # A permanent zone's end date is only the end of the published dataset's validity:
            # the file is read again long before it, so it is not shown as the zone ending.
            permanent = str(item.get("permanent", "")).upper() == "YES"
            result.append(TimeWindow(start, None if permanent else end))
            continue
        horizon_end = min(end or now + SCHEDULE_HORIZON, now + SCHEDULE_HORIZON)
        day = max(start, now - timedelta(days=1)).date()
        while datetime.combine(day, time(0, tzinfo=UTC)) < horizon_end:
            for s in schedule:
                if not _on_day(s, day.weekday()):
                    continue
                w_start = datetime.combine(day, parse_clock(s.get("startTime", "00:00:00")))
                w_end = datetime.combine(day, parse_clock(s.get("endTime", "23:59:59")))
                if w_end <= w_start:
                    w_end += timedelta(days=1)
                w_start, w_end = max(w_start, start), min(w_end, end) if end else w_end
                if w_start < w_end:
                    result.append(TimeWindow(w_start, w_end))
            day += timedelta(days=1)
    return result


def _whole_day(entry: dict[str, Any]) -> bool:
    return (
        "ANY" in (entry.get("day") or ["ANY"])
        and entry.get("startTime", "00:00:00Z").startswith("00:00")
        and entry.get("endTime", "23:59:59Z").startswith("23:59")
    )


def _on_day(entry: dict[str, Any], weekday: int) -> bool:
    days = entry.get("day") or ["ANY"]
    return "ANY" in days or any(DAYS.get(d) == weekday for d in days)


def rings_of(projection: dict[str, Any]) -> list[list[tuple[float, float]]]:
    """GeoJSON-style [lon, lat] coordinates to rings of (lat, lon)."""
    kind = projection.get("type")
    if kind == "Polygon":
        polygons = [projection["coordinates"]]
    elif kind == "MultiPolygon":
        polygons = projection["coordinates"]
    elif kind == "Circle":
        lon, lat = projection["center"]
        return [circle((lat, lon), float(projection["radius"]))]
    else:
        return []
    # The outer ring of each polygon; UAS zones have no holes in practice.
    return [closed([(lat, lon) for lon, lat, *_ in polygon[0]]) for polygon in polygons if polygon]


def parse_uas_zones(text: str | bytes, now: datetime) -> AdapterResult:
    """Parse the whole file. Slow: run in an executor thread."""
    data = json_loads(text)
    result = AdapterResult(fetched=now)
    for feature in data.get("features", []):
        ident = feature.get("identifier") or "?"
        restriction = RESTRICTIONS.get(feature.get("restriction", ""))
        if restriction is None:
            result.skipped.append(f"{ident}: restriction {feature.get('restriction')}")
            continue
        for index, geometry in enumerate(feature.get("geometry") or []):
            rings = rings_of(geometry.get("horizontalProjection") or {})
            if not rings:
                result.skipped.append(f"{ident}: geometry {geometry.get('horizontalProjection', {}).get('type')}")
                continue
            unit = geometry.get("uomDimensions", "M")
            result.zones.append(
                AirspaceZone(
                    id=ident if index == 0 else f"{ident}-{index}",
                    name=feature.get("name") or ident,
                    zone_type=ZoneType.UAS,
                    restriction=restriction,
                    source=SOURCE,
                    rings=rings,
                    lower=altitude(geometry.get("lowerLimit"), unit, geometry.get("lowerVerticalReference"), SURFACE),
                    upper=altitude(geometry.get("upperLimit"), unit, geometry.get("upperVerticalReference"), UNLIMITED),
                    windows=windows(feature.get("applicability") or [], now),
                    reason=list(feature.get("reason") or []),
                    message=(feature.get("extendedProperties") or {}).get("exceptionPermit") or feature.get("message"),
                )
            )
    return result


def _digest(text: bytes) -> str:
    return hashlib.sha256(text).hexdigest()


class TraficomUasAdapter(BaseAirspaceAdapter):
    """The server sends no ETag or Last-Modified (checked 2026-12-19), so the file is
    fetched whole every 6 hours and parsed again only when its content changed.
    The lang parameter changes nothing yet; the Finnish texts are what Traficom publishes.
    """

    key = SOURCE
    interval = timedelta(hours=6)

    def __init__(self, hass, session) -> None:
        super().__init__(hass, session)
        self._digest: str | None = None

    async def async_fetch(self) -> AdapterResult:
        text = await self.get(URL)
        if text is None:  # 304, in case the server starts sending validators.
            if self.last is not None:
                return self.last
            self.etag = self.last_modified = None
            text = await self.get(URL)
        digest = await self.hass.async_add_executor_job(_digest, text)
        if self.last is not None and digest == self._digest:
            return self.last
        now = datetime.now(UTC)
        self.last = await self.hass.async_add_executor_job(parse_uas_zones, text, now)
        self._digest = digest
        _LOGGER.debug("Traficom UAS zones: %s zones, %s skipped", len(self.last.zones), len(self.last.skipped))
        return self.last
