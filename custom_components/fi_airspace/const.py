"""Constants for Suomen ilmatila (fi_airspace)."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "fi_airspace"
NAME: Final = "Suomen ilmatila"
ATTRIBUTION: Final = "Traficom (UAS-ilmatilavyöhykkeet), Fintraffic ANS (ais.fi)"

# How often each location is evaluated again: windows open and close between source fetches.
UPDATE_INTERVAL: Final = timedelta(minutes=5)

# Setting up waits at most this long for aircraft, birds and drone flights; slower ones arrive later.
SETUP_PATIENCE_S: Final = 10
# A location that already has its areas waits at most this long for a slow source before it goes on with them.
SOURCE_PATIENCE_S: Final = 10

CONF_RADIUS: Final = "radius"
CONF_ZONE_TYPES: Final = "zone_types"
CONF_ALTITUDE_BAND: Final = "altitude_band"
CONF_SOURCES: Final = "sources"

DEFAULT_RADIUS_KM: Final = 15.0
MIN_RADIUS_KM: Final = 1
MAX_RADIUS_KM: Final = 100

# What the user can choose to follow.
ZONE_TYPE_OPTIONS: Final = ["prohibited", "restricted", "danger", "uas", "new_areas"]
DEFAULT_ZONE_TYPES: Final = ["prohibited", "restricted", "danger", "uas", "new_areas"]

# Heights above the ground at the location, in metres.
ALTITUDE_BANDS: Final[dict[str, tuple[float, float]]] = {
    "drone": (0.0, 120.0),
    "low": (0.0, 500.0),
    "all": (0.0, 20117.0),  # FL660
}
DEFAULT_ALTITUDE_BAND: Final = "drone"

SOURCE_AIS: Final = "ais"
SOURCE_UAS: Final = "traficom_uas"
SOURCE_OPTIONS: Final = [SOURCE_AIS, SOURCE_UAS]

# Zones starting within this are shown, and one starting at home within it is a caution.
AHEAD: Final = timedelta(hours=24)
# The most zones listed in attributes; the rest are counted.
MAX_LISTED_ZONES: Final = 50

STATUS_FREE: Final = "free"
STATUS_CAUTION: Final = "caution"
STATUS_RESTRICTED: Final = "restricted"
STATUS_COLORS: Final = {STATUS_FREE: "green", STATUS_CAUTION: "amber", STATUS_RESTRICTED: "red"}

EVENT_NEW_RESTRICTION: Final = f"{DOMAIN}_new_restriction"
EVENT_AIRCRAFT_NEARBY: Final = f"{DOMAIN}_aircraft_nearby"

# Aircraft from ADS-B.
CONF_AIRCRAFT_SOURCE: Final = "aircraft_source"
CONF_RECEIVER_URL: Final = "receiver_url"
AIRCRAFT_OFF: Final = "off"
AIRCRAFT_ADSBFI: Final = "adsbfi"
AIRCRAFT_RECEIVER: Final = "receiver"
AIRCRAFT_SOURCE_OPTIONS: Final = [AIRCRAFT_ADSBFI, AIRCRAFT_RECEIVER, AIRCRAFT_OFF]
DEFAULT_AIRCRAFT_SOURCE: Final = AIRCRAFT_ADSBFI
AIRCRAFT_INTERVALS: Final = {AIRCRAFT_ADSBFI: timedelta(seconds=15), AIRCRAFT_RECEIVER: timedelta(seconds=5)}
AIRCRAFT_ATTRIBUTION: Final = "adsb.fi (https://adsb.fi), reitit: Virtual Radar Server standing data (CC0)"
RECEIVER_ATTRIBUTION: Final = "Oma ADS-B-vastaanotin, reitit: Virtual Radar Server standing data (CC0)"
STORAGE_VERSION: Final = 1
STORAGE_KEY: Final = f"{DOMAIN}.sources"

# Bird observations from laji.fi.
CONF_BIRDS: Final = "birds"
CONF_LAJI_TOKEN: Final = "laji_token"
CONF_BIRD_DAYS: Final = "bird_days"
DEFAULT_BIRD_DAYS: Final = 7
MIN_BIRD_DAYS: Final = 1
MAX_BIRD_DAYS: Final = 30
BIRD_INTERVAL: Final = timedelta(minutes=30)
# After a failure, so that one missed answer does not leave the birds out for half an hour.
BIRD_RETRY_INTERVAL: Final = timedelta(minutes=5)
BIRD_ATTRIBUTION: Final = "Lintuhavainnot: laji.fi / Suomen Lajitietokeskus (CC BY 4.0, CC BY-NC 4.0)"
EVENT_BIRD_SPECIES: Final = f"{DOMAIN}_bird_species"

# Announced drone flights from the public map of Fintraffic Sky.
CONF_DRONE_FLIGHTS: Final = "drone_flights"
DRONE_FLIGHT_INTERVAL: Final = timedelta(minutes=5)
DRONE_FLIGHT_ATTRIBUTION: Final = "Droonilennot: Fintraffic Sky (https://sky.fintraffic.fi)"
EVENT_DRONE_FLIGHT: Final = f"{DOMAIN}_drone_flight"
