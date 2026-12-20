"""Bird observations near a location from the Finnish Biodiversity Information Facility (laji.fi).

The data warehouse returns observations people have reported, with the place
as a centre point and its accuracy in metres. Sensitive species are coarsened
or hidden by laji.fi before they reach the open API; coarse places are left
out here so the map never shows a misleading point. Observers' names are never
requested.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

from .aircraft import bearing_deg, haversine_m

# laji.fi informal taxon group "Linnut" (birds).
BIRDS_GROUP = "MVL.1"
# Observations listed in attributes; the rest are counted.
MAX_LISTED_OBSERVATIONS = 100
# Places less accurate than this are left out (laji.fi rounds accuracy on a log scale: 1, 10, 100, 1000 m).
MAX_ACCURACY_M = 1000

SELECTED_FIELDS = (
    "unit.unitId",
    "unit.linkings.taxon.qname",
    "unit.linkings.taxon.scientificName",
    "unit.linkings.taxon.vernacularName",
    "unit.interpretations.individualCount",
    "gathering.conversions.wgs84CenterPoint.lat",
    "gathering.conversions.wgs84CenterPoint.lon",
    "gathering.eventDate.begin",
    "gathering.interpretations.coordinateAccuracy",
    "gathering.interpretations.municipalityDisplayname",
    "document.licenseId",
)


@dataclass(slots=True)
class BirdObservation:
    id: str
    taxon: str
    scientific: str | None
    name_fi: str | None
    name_sv: str | None
    name_en: str | None
    count: int | None
    date: str
    lat: float
    lon: float
    accuracy_m: int | None
    municipality: str | None
    license: str | None
    distance_km: float = 0.0
    bearing: int | None = None

    def name(self, language: str) -> str:
        """The species name in the user's language, then Finnish, English or the scientific name."""
        by_lang = {"fi": self.name_fi, "sv": self.name_sv, "en": self.name_en}
        return by_lang.get(language[:2]) or self.name_fi or self.name_en or self.scientific or self.taxon


@dataclass(slots=True)
class Species:
    taxon: str
    observation: BirdObservation  # the latest one
    observations: int
    individuals: int | None


def _license(uri: str | None) -> str | None:
    """'http://tun.fi/MY.intellectualRightsCC-BY' -> 'CC-BY'."""
    if not uri:
        return None
    tail = uri.rsplit("/", 1)[-1]
    return tail.split("intellectualRights", 1)[-1] or tail


def parse_observations(payload: dict[str, Any], center: tuple[float, float], radius_km: float) -> list[BirdObservation]:
    """Observations within the radius, newest first, then nearest first."""
    found: list[BirdObservation] = []
    for item in payload.get("results") or []:
        unit = item.get("unit") or {}
        gathering = item.get("gathering") or {}
        taxon = (unit.get("linkings") or {}).get("taxon") or {}
        point = (gathering.get("conversions") or {}).get("wgs84CenterPoint") or {}
        interp = gathering.get("interpretations") or {}
        date = (gathering.get("eventDate") or {}).get("begin")
        try:
            lat, lon = float(point["lat"]), float(point["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not taxon.get("qname") or not date:
            continue
        accuracy = interp.get("coordinateAccuracy")
        if accuracy is not None and accuracy > MAX_ACCURACY_M:
            continue
        distance = haversine_m(center, (lat, lon)) / 1000
        if distance > radius_km:
            continue
        names = taxon.get("vernacularName") or {}
        count = (unit.get("interpretations") or {}).get("individualCount")
        found.append(
            BirdObservation(
                id=str(unit.get("unitId") or f"{taxon['qname']}:{date}:{lat}:{lon}").rsplit("/", 1)[-1],
                taxon=taxon["qname"],
                scientific=taxon.get("scientificName"),
                name_fi=names.get("fi"),
                name_sv=names.get("sv"),
                name_en=names.get("en"),
                count=int(count) if isinstance(count, int | float) else None,
                date=str(date),
                lat=round(lat, 5),
                lon=round(lon, 5),
                accuracy_m=int(accuracy) if isinstance(accuracy, int | float) else None,
                municipality=interp.get("municipalityDisplayname"),
                license=_license((item.get("document") or {}).get("licenseId")),
                distance_km=round(distance, 2),
                bearing=round(bearing_deg(center, (lat, lon))),
            )
        )
    found.sort(key=lambda o: o.distance_km)
    found.sort(key=lambda o: o.date, reverse=True)
    return found


def parse_payload(raw: bytes, center: tuple[float, float], radius_km: float) -> list[BirdObservation]:
    """Decode and parse in one go, in the executor."""
    return parse_observations(json.loads(raw), center, radius_km)


def species_of(observations: list[BirdObservation]) -> list[Species]:
    """One entry per species, the most observed first."""
    by_taxon: dict[str, Species] = {}
    for o in observations:  # newest first, so the first seen is the latest
        s = by_taxon.get(o.taxon)
        if s is None:
            by_taxon[o.taxon] = Species(o.taxon, o, 1, o.count)
            continue
        s.observations += 1
        if o.count is not None:
            s.individuals = (s.individuals or 0) + o.count
    return sorted(by_taxon.values(), key=lambda s: (-s.observations, s.observation.name("fi")))


def observation_attributes(o: BirdObservation, language: str) -> dict[str, Any]:
    return {
        "id": o.id,
        "species": o.name(language),
        "scientific_name": o.scientific,
        "taxon": o.taxon,
        "count": o.count,
        "date": o.date,
        "lat": o.lat,
        "lon": o.lon,
        "accuracy_m": o.accuracy_m,
        "municipality": o.municipality,
        "distance_km": o.distance_km,
        "bearing": o.bearing,
        "license": o.license,
    }


def species_attributes(s: Species, language: str) -> dict[str, Any]:
    return {
        "species": s.observation.name(language),
        "scientific_name": s.observation.scientific,
        "taxon": s.taxon,
        "observations": s.observations,
        "individuals": s.individuals,
        "latest": s.observation.date,
        "distance_km": s.observation.distance_km,
    }
