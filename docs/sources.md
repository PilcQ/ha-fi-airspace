# Data sources

Checked on 19 December 2026. Every request goes through Home Assistant's shared aiohttp session with a timeout: 10 seconds for aircraft positions, 30 seconds for the others. ENR 5.1 and the AIP supplements share one 30 second timeout, and a whole round of drone flights takes at most 60 seconds. A source that fails or is slow never holds up the others: locations go on with what was read before. Parsing runs in an executor thread, never in the event loop.

## 1. Traficom – UAS geographical zones (UAS-ilmatilavyöhykkeet)

| | |
| --- | --- |
| Adapter | `adapters/traficom_uas.py` |
| Endpoint | `https://eservices.traficom.fi/Ilmatilasovellus/api/uas-reservations/json?lang=fi` |
| Publisher's page | [UAS-ilmatilavyöhykkeet koneluettavassa muodossa](https://www.traficom.fi/fi/miehittamaton-ilmailu/uas-ilmatilavyohykkeet-koneluettavassa-muodossa) |
| Format | EUROCAE ED-269 JSON (`title`, `description`, `features[]`), about 1.7 MB, served as an attachment `uas_reservations.json` |
| Terms | Offered to external service providers and for loading into drones. No licence named; the data must not be used unlawfully or in ways that endanger privacy. Some zones' `exceptionPermit` texts contain operators' contact details, so the integration shows them only in the zone's own details and never logs them. |
| Update cycle | With the AIRAC cycle. Polled every **6 hours**. |
| Caching | The server sends **no ETag or Last-Modified**. The adapter still sends conditional headers in case they appear, and skips parsing when the SHA-256 of the body has not changed. |
| `lang` | `fi`, `en` and `sv` return the same Finnish texts (checked 19.12.2026). |

Schema seen on 19.12.2026 (746 features):

| Field | Values |
| --- | --- |
| `identifier` | `EFHKUASA`, `FIN306`, … |
| `type` | `COMMON` |
| `restriction` | `REQ_AUTHORISATION` 591, `NO_RESTRICTION` 120, `PROHIBITED` 35 (`CONDITIONAL` is in ED-269 and handled too) |
| `reason` | `SENSITIVE` 580, `AIR_TRAFFIC` 166 |
| `applicability[]` | `permanent` (all `YES`), `startDateTime`, `endDateTime`, `schedule[]` of `day`, `startTime`, `endTime` |
| `geometry[]` | always one item; `horizontalProjection` always `Polygon` (`Circle` and `MultiPolygon` from ED-269 are handled too); `lowerLimit`/`upperLimit` optional; `uomDimensions` `M` with `AGL` (632) or `FT` with `AMSL` (114) |
| `extendedProperties.exceptionPermit` | free text: how to get permission (707 features) |

Normalisation: `restriction` → `prohibited` / `authorisation` / `conditional`; heights to metres with their reference; a missing lower limit is the surface and a missing upper limit is unlimited; `endDateTime` is the end of validity; a schedule other than all day every day is opened into windows for the next 8 days.

## 2. Fintraffic ANS (AIS Finland) – NOTAMs and the AIP

| | |
| --- | --- |
| Adapter | `adapters/ais_notam.py`, parsing in `adapters/ais/` vendored from [jesmak/finnish_airspace](https://github.com/jesmak/finnish_airspace) (MIT) |
| Bulletin | `https://www.ais.fi/bulletins/efinen.htm` – pre-flight information bulletin, Helsinki FIR (IFR), ISO-8859-1 HTML |
| ENR 5.1 | `https://www.ais.fi/eaip/currently_effective/eAIP/EF-ENR%205.1-en-GB.html` – permanent P, R and D areas, UTF-8 HTML |
| AIP SUP | `https://www.ais.fi/aipsup/Sup/S{year}/EF_SUP_{A_}{year}_{nnn}_en.pdf` – temporary areas, PDF (parsed with pure-Python `pypdf`) |
| Terms | Fintraffic ANS owns the copyright. By AIP GEN 0.1 the aeronautical information products may be refined and used for research without a fee or agreement; only reselling them as such needs one. |
| Update cycle | The bulletin is updated every 30 minutes and says when next. Polled every **15 minutes** by default (the spec's 10–15 min), with `If-None-Match`/`If-Modified-Since`. ENR 5.1 once a day, each supplement once. |
| Caching | ETag and Last-Modified on the bulletin. A CDN node behind the others can serve an older page; the newer one already read is kept. ENR 5.1 and the supplements are stored on disk (Phase 2), so a day the AIP is down does not empty the map. |

What becomes a zone: each set of areas one NOTAM activates (`ACT`) or establishes with its own shape (circle or corner points), while in force or starting within 24 hours, plus the ENR 5.1 areas in force without a NOTAM (H24 or a fixed schedule; those with a fixed schedule are treated as always in force, the safe side). P → prohibited, R → authorisation, D → information.

State-border stretches (EFR100, EFD400) use the National Land Survey of Finland's border line, CC BY 4.0, bundled as `adapters/ais/border.json` (see `LICENSE-border`).

## 3. Aircraft – adsb.fi, your own receiver and VRS routes

| | |
| --- | --- |
| Adapter | `adapters/adsb.py`, parsing in `aircraft.py`, coordinator `aircraft_coordinator.py` |
| adsb.fi | `https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{NM}` – aircraft within a radius (at most 250 NM), ADSBExchange v2 JSON (`ac[]`, `now` in ms) |
| Terms | Free for personal, non-commercial use; cite adsb.fi with a link (done in the attribution and on the card). At most one request a second: a shared limiter spaces the requests of all locations 3 s apart. |
| Own receiver | `aircraft.json` of readsb, dump1090-fa or tar1090 (`aircraft[]`, `now` in seconds), read every 5 seconds. Only the address is stored; diagnostics say only whether one is set. |
| Routes | [vradarserver/standing-data](https://github.com/vradarserver/standing-data), CC0: `routes/schema-01/{c}/{CODE}-all.csv` (or `-{n}.csv` for the largest airlines) and `airports/schema-01/{c}/{XX}.csv` from raw.githubusercontent.com. Each file is cached for 24 hours and at most 4 new callsigns are looked up per update, in the background; after a failure lookups pause for 2 minutes. A route is shown only when the aircraft is within max(60 km, 15 % of the leg) of the leg. |
| Left out | adsb.lol route API (answered 201 with an empty body, then 429); OpenSky (needs an account for useful limits); Flightradar24 and FlightAware (commercial, no open terms). |

Normalisation: altitude from barometric feet to metres (`ground` → on the ground, left out by default), speed from knots to km/h, vertical rate from ft/min to m/s, emitter category A1–A7/B1–B7 to plane, helicopter, glider, balloon, ultralight or drone (with known helicopter type designators when the category is missing). Surface vehicles (C*) are skipped. Positions older than 60 s are dropped. Tracks are kept in memory for 15 minutes, at most 60 points per aircraft.

## 3b. Bird observations – laji.fi

| | |
| --- | --- |
| Adapter | `adapters/laji.py`, parsing in `birds.py`, coordinator `bird_coordinator.py` (every 30 minutes) |
| Endpoint | `https://api.laji.fi/warehouse/query/unit/list` with `informalTaxonGroupId=MVL.1` (birds), `wgs84CenterPoint=latMin:latMax:lonMin:lonMax:WGS84` (the radius's bounding box), `time=-{days-1}/0`, `coordinateAccuracyMax=1000`, `orderBy=gathering.eventDate.begin DESC`, `pageSize=500` and only the fields used (`selected=`). Rows outside the circle are dropped after the query. |
| Access | A personal access token (`POST /api-user` with an email address, sent by email), in the `Authorization: Bearer` header. The config flow checks it with `GET /api-user`, which sends no location. 401/403 → the token was refused. |
| Data | Observations from the FinBIF data warehouse (Tiira, Vihko, iNaturalist Finland and others), usually the same day. Sensitive species are coarsened or hidden by laji.fi. Observer names (`gathering.team`) are never requested. |
| Licence | Per record, CC BY 4.0 or CC BY-NC 4.0 (`document.licenseId`); attribution "laji.fi / Finnish Biodiversity Information Facility" on the sensors and the card. |
| Left out | satelliitti.laji.fi (GPS-tagged birds): its map uses internal, undocumented endpoints and has had no new tagging since 2022. |

## 3c. Announced drone flights – Fintraffic Sky

| | |
| --- | --- |
| Adapter | `adapters/fintraffic_sky.py`, parsing in `drone_flights.py`, coordinator `drone_coordinator.py` (every 5 minutes, shared by all locations). Off by default. |
| Endpoint | `POST https://sky.fintraffic.fi/drone/flights` with `{"date": "MM/DD/YYYY"}`, for yesterday, today and tomorrow. It needs the anti-forgery token and cookies that `GET https://sky.fintraffic.fi/` gives to every visitor. |
| Status | **Not a published API.** It is what the public map calls without logging in (checked 31.12.2026). No terms for reuse were found, so it can change or close without notice. |
| Data | `id`, `status`, `date`, `startTime` and `endTime` (UTC), `altitude` (m AGL), `drone`, `flightReason`, `pathMode` (`Circle` or `Polygon`), `coordinates` (`lat lon,lat lon`), `radius` (m) |
| Personal data | `pilotName` and `pilotTel` are in the answer. `parse_flights` drops them, and cuts names, phone numbers and e-mail addresses out of `drone` and `flightReason`. They are never stored, logged, shown or sent in events. |

## 4. AUP/UUP (Eurocontrol)

Daily activations of reservable areas (TSA/TRA) are published through Eurocontrol NM B2B, which needs a contract and a certificate. Not used. The NOTAM bulletin carries the activations that matter on the ground.

## Left out of the original spec

| Source | Why |
| --- | --- |
| Droneinfo.fi | Its map is now Fintraffic's [sky.fintraffic.fi](https://sky.fintraffic.fi). The zones it shows are Traficom's file above. The site's own AJAX calls are not a public API. |
| Aviamaps | Commercial service with no public API or terms for third-party use. |
| Flyk | Commercial service with no public API or terms for third-party use. |
| DJI GeoZones | Manufacturer data, often behind Finnish temporary restrictions; the spec rules it out too. |

## Possible later sources

- **Aircraft (ADS-B):** for the map in the example screenshot, an open feed such as adsb.lol (ODbL) or a local receiver (readsb/tar1090 `aircraft.json`).
- **Obstacles:** ais.fi publishes daily obstacle CSV files.
