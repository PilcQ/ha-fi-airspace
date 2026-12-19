"""Data shapes shared by the adapters, the geometry and the entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

# Latitude and longitude, in degrees (WGS84).
Point = tuple[float, float]
# A closed ring of points; the first point is repeated at the end.
Ring = list[Point]


class ZoneType(StrEnum):
    """What kind of airspace a zone is. Values are stable: they appear in attributes."""

    PROHIBITED = "P"
    RESTRICTED = "R"
    DANGER = "D"
    CTR = "CTR"
    TMA = "TMA"
    UAS = "UAS"
    NOTAM = "NOTAM"


class Restriction(StrEnum):
    """How strongly a zone limits flying, from the point of view of a drone pilot."""

    PROHIBITED = "prohibited"  # No flying.
    AUTHORISATION = "authorisation"  # Flying needs a permit or the controller's clearance.
    CONDITIONAL = "conditional"  # Allowed with conditions (for example a model flying field).
    INFO = "info"  # For information (danger areas and the like).


class VerticalReference(StrEnum):
    AGL = "AGL"  # Above ground level.
    AMSL = "AMSL"  # Above mean sea level.
    FL = "FL"  # Flight level, hundreds of feet on the standard pressure.


@dataclass(frozen=True, slots=True)
class Altitude:
    """A height limit, kept in metres together with its reference."""

    metres: float
    reference: VerticalReference

    @property
    def is_surface(self) -> bool:
        return self.metres <= 0 and self.reference is not VerticalReference.FL


SURFACE = Altitude(0.0, VerticalReference.AGL)
UNLIMITED = Altitude(20117.0, VerticalReference.FL)  # FL660


@dataclass(frozen=True, slots=True)
class TimeWindow:
    start: datetime
    end: datetime | None  # None: no end given.


@dataclass(slots=True)
class AirspaceZone:
    """One area, from whichever source, in one shape."""

    id: str
    name: str
    zone_type: ZoneType
    restriction: Restriction
    source: str
    rings: list[Ring]
    lower: Altitude = SURFACE
    upper: Altitude = UNLIMITED
    # Empty: in force all the time.
    windows: list[TimeWindow] = field(default_factory=list)
    reason: list[str] = field(default_factory=list)
    message: str | None = None
    notam_ids: list[str] = field(default_factory=list)

    def active_at(self, moment: datetime) -> bool:
        if not self.windows:
            return True
        return any(w.start <= moment and (w.end is None or moment < w.end) for w in self.windows)

    def next_change(self, moment: datetime) -> datetime | None:
        """When the zone next switches on or off, if known."""
        times = [t for w in self.windows for t in (w.start, w.end) if t is not None and t > moment]
        return min(times, default=None)


@dataclass(frozen=True, slots=True)
class NotamMessage:
    id: str
    text: str
    start: datetime
    end: datetime | None
    estimated: bool = False
    schedule: str | None = None
    raw: str | None = None
