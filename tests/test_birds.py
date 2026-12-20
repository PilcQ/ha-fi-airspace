"""Bird observations from laji.fi: parsing, places, species and the query."""

from __future__ import annotations

import copy
import itertools
import json

from custom_components.fi_airspace.adapters.laji import bounding_box, query
from custom_components.fi_airspace.birds import (
    BIRDS_GROUP,
    MAX_ACCURACY_M,
    observation_attributes,
    parse_observations,
    parse_payload,
    species_attributes,
    species_of,
)

from .conftest import FIXTURES

HELSINKI = (60.17, 24.94)
RAW = (FIXTURES / "laji_birds.json").read_bytes()
PAYLOAD = json.loads(RAW)


def test_parse_real_response() -> None:
    obs = parse_payload(RAW, HELSINKI, 10)
    assert len(obs) == 59  # one of the 60 is just outside the circle, in the corner of the box
    assert [o.date for o in obs] == sorted((o.date for o in obs), reverse=True)
    first = obs[0]
    assert first.name("fi") == "varpunen"
    assert first.name("sv") == "gråsparv"
    assert first.name("en") == "House Sparrow"
    assert first.name("de") == "varpunen"
    assert first.scientific == "Passer domesticus"
    assert first.license == "CC-BY"
    assert first.municipality == "Helsinki"
    assert first.accuracy_m == 1
    assert 0 < first.distance_km <= 10
    assert first.id == "JX.2629105#3"


def test_same_day_sorted_by_distance() -> None:
    obs = parse_payload(RAW, HELSINKI, 10)
    for a, b in itertools.pairwise(obs):
        if a.date == b.date:
            assert a.distance_km <= b.distance_km


def test_coarse_places_and_broken_rows_are_left_out() -> None:
    payload = copy.deepcopy(PAYLOAD)
    coarse = copy.deepcopy(payload["results"][0])
    coarse["gathering"]["interpretations"]["coordinateAccuracy"] = 10000
    no_place = copy.deepcopy(payload["results"][0])
    del no_place["gathering"]["conversions"]
    no_taxon = copy.deepcopy(payload["results"][0])
    no_taxon["unit"]["linkings"] = {}
    payload["results"] = [coarse, no_place, no_taxon]
    assert parse_observations(payload, HELSINKI, 10) == []
    assert MAX_ACCURACY_M == 1000


def test_radius() -> None:
    assert len(parse_observations(PAYLOAD, HELSINKI, 100)) == 60
    assert parse_observations(PAYLOAD, HELSINKI, 1) == []
    assert parse_observations({}, HELSINKI, 10) == []


def test_species() -> None:
    species = species_of(parse_payload(RAW, HELSINKI, 10))
    assert len(species) == 21
    top = species[0]
    assert top.observation.name("fi") == "mustarastas"
    assert top.observations == 10
    assert top.individuals == 12
    attrs = species_attributes(top, "fi")
    assert attrs["species"] == "mustarastas"
    assert attrs["latest"] == top.observation.date
    assert sum(s.observations for s in species) == 59


def test_observation_attributes_have_no_people() -> None:
    attrs = observation_attributes(parse_payload(RAW, HELSINKI, 10)[0], "en")
    assert attrs["species"] == "House Sparrow"
    assert set(attrs) == {
        "id", "species", "scientific_name", "taxon", "count", "date", "lat", "lon",
        "accuracy_m", "municipality", "distance_km", "bearing", "license",
    }  # fmt: skip
    assert "team" not in json.dumps(PAYLOAD)


def test_query() -> None:
    q = query(HELSINKI, 10, 7)
    assert q["informalTaxonGroupId"] == BIRDS_GROUP
    assert q["time"] == "-6/0"
    assert q["coordinateAccuracyMax"] == "1000"
    assert "team" not in q["selected"]
    assert query(HELSINKI, 10, 1)["time"] == "0/0"
    assert bounding_box(HELSINKI, 10) == "60.08:60.26:24.759:25.121:WGS84"
