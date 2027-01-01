# Suomen ilmatila – Finnish airspace for Home Assistant

[![Validate](https://github.com/PilcQ/ha-fi-airspace/actions/workflows/validate.yml/badge.svg)](https://github.com/PilcQ/ha-fi-airspace/actions/workflows/validate.yml)
[![Tests](https://github.com/PilcQ/ha-fi-airspace/actions/workflows/tests.yml/badge.svg)](https://github.com/PilcQ/ha-fi-airspace/actions/workflows/tests.yml)
[![Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-fi-airspace&category=integration)
[![Release](https://img.shields.io/github/v/release/PilcQ/ha-fi-airspace)](https://github.com/PilcQ/ha-fi-airspace/releases)
[![License](https://img.shields.io/github/license/PilcQ/ha-fi-airspace)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.2%2B-41BDF5?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Installations](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&label=installations&query=%24.fi_airspace.total&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json)](https://analytics.home-assistant.io/)
[![Last commit](https://img.shields.io/github/last-commit/PilcQ/ha-fi-airspace)](https://github.com/PilcQ/ha-fi-airspace/commits/main)
[![Issues](https://img.shields.io/github/issues/PilcQ/ha-fi-airspace)](https://github.com/PilcQ/ha-fi-airspace/issues)
[![Stars](https://img.shields.io/github/stars/PilcQ/ha-fi-airspace?style=flat)](https://github.com/PilcQ/ha-fi-airspace/stargazers)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/pilcq)

Can I fly my drone here today? Follow the drone zones, prohibited, restricted and danger areas and NOTAM restrictions around your home or cottage in Finland. The integration combines Traficom's UAS geographical zones with the NOTAMs and the AIP that Fintraffic ANS publishes at ais.fi, and tells you whether the airspace at your place is **free**, needs **caution** or is **restricted**, with a map card of the areas near you. Aircraft and helicopters flying nearby are on the map too, coloured by altitude, with their recent track and planned route, and you can turn on the drone flights announced nearby. No API key needed.

<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-fi-airspace/main/images/card.png" alt="Map card with drone zones, restricted areas, nearby aircraft coloured by altitude, announced drone flights and bird observations" width="480"></p>

> 🇫🇮 **Suomeksi:** Voiko tänään lennättää? Integraatio seuraa kotisi tai mökkisi ympärillä olevia UAS-ilmatilavyöhykkeitä, kielto-, rajoitus- ja vaara-alueita sekä NOTAM-rajoituksia. Tiedot tulevat Traficomin UAS-vyöhykkeistä ja Fintraffic ANS:n (ais.fi) NOTAMeista ja AIP:stä. Tila on **vapaa**, **huomio** tai **rajoitettu**, ja mukana tulee karttakortti lähialueen alueista. Kartalla näkyvät myös lähellä lentävät lentokoneet ja helikopterit korkeuden mukaan väritettyinä, kuljettu reitti ja suunniteltu lentoreitti (adsb.fi tai oma ADS-B-vastaanotin). Halutessasi näet myös lähelle ilmoitetut droonilennot Fintraffic Skyn julkiselta kartalta: milloin, kuinka korkealla ja kuinka kaukana. Lennättäjän nimeä ei näytetä. Halutessasi kartalle tulevat myös lähialueen tuoreet lintuhavainnot laji.fi:stä (vaatii maksuttoman laji.fi-avaimen). Muuhun API-avainta ei tarvita. Käyttöliittymä on suomeksi ja englanniksi, kortti myös ruotsiksi.

> ⚠️ **For guidance only.** This is not an official flight planning service. Always check the [Fintraffic Sky](https://sky.fintraffic.fi/) map and Traficom's [where flying is prohibited](https://traficom.fi/en/unmanned-aviation/where-flying-prohibited) before you fly.

> 🌐 **Suomeksi, kuvien kanssa:** [mitä integraatio tekee ja miten saat sen käyttöön](https://www.kulppalabs.fi/home-assistant/suomen-ilmatila/) · *Introduction in Finnish at KulppaLabs*

## Features

- **Airspace status** at your place: free, caution or restricted, with the reason and how long it lasts.
- **Restricted at home** binary sensor, on when a prohibited or restricted area covers your location in the height band you follow.
- **Active zones** and **NOTAMs** near you, with the details as attributes.
- **Nearest restriction** and its distance.
- **`fi_airspace_new_restriction` event** when a NOTAM sets up a new prohibited or restricted area near you, such as a restriction for a rescue operation.
- **Aircraft and helicopters nearby** from the open [adsb.fi](https://adsb.fi) network or your own ADS-B receiver: how many there are, the nearest one, and each one's type, registration and its country, altitude, speed and distance. A small icon before the name shows whether it is climbing, descending or flying level, and a flag where it is registered. The details add the altitude selected in the autopilot, and the wind and outside temperature up there, for the aircraft that send them.
- **Flight tracks and routes:** the last 15 minutes of each aircraft's track, coloured by altitude, and the planned departure and destination airport where public route data knows the flight.
- **`fi_airspace_aircraft_nearby` event** when a new aircraft enters the radius, for helicopter and low-flight notifications.
- **Bird observations nearby** (optional) from [laji.fi](https://laji.fi), the Finnish Biodiversity Information Facility: recent bird observations within the radius on the map and in a list by species, and a **`fi_airspace_bird_species` event** when a species not seen in the chosen days turns up. Needs a free laji.fi access token.
- **Announced drone flights** (optional) from the public map of [Fintraffic Sky](https://sky.fintraffic.fi): the drone flights pilots have announced within the radius, now or in the next 24 hours, on the map and in a list, and a **`fi_airspace_drone_flight` event** when one is announced or starts. The pilot's name and phone number are never stored or shown.
- **Height bands:** drone (0–120 m above ground), low airspace (0–500 m) or all heights. Areas that start above your band do not change the status.
- **Several locations**, for example *Koti* and *Mökki*, each with its own radius, area types and sensors. The sources are fetched once for all of them.
- **Dashboard cards included:** a map card with the areas, aircraft, drone flights and birds, a list by distance with the NOTAM text and each aircraft's details, and a compact status card. They install and register themselves with the integration.
- **Six blueprints** for notifications, and two ready dashboards.
- **Languages:** Finnish and English (the cards also Swedish).

## Installation

### Marketplace (recommended)

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-fi-airspace&category=integration)

1. Click the button above, or open **Settings → Marketplace**, choose **⋮ → Custom repositories** and add `https://github.com/PilcQ/ha-fi-airspace` as an **Integration**.
2. Download **Suomen ilmatila** and restart Home Assistant.
3. Add the integration (see [Configuration](#configuration)).

### Manual

1. Download `fi_airspace.zip` from the [latest release](https://github.com/PilcQ/ha-fi-airspace/releases/latest).
2. Unpack it into `config/custom_components/fi_airspace/`.
3. Restart Home Assistant.

## Configuration

[![Open your Home Assistant instance and start setting up the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fi_airspace)

Go to **Settings → Devices & services → Add integration** and search for **Suomen ilmatila**.

| Setting | What it does | Default |
| --- | --- | --- |
| Name | Name of the location, such as *Koti* or *Mökki*. Shown in the device name. | Home Assistant's location name |
| Location and radius | The point to look around and a radius of 1–100 km. | Home Assistant's home, 15 km |
| Areas to follow | Prohibited (P), restricted (R), danger (D), drone zones (UAS) and new temporary NOTAM areas. | All |
| Height band | Drone 0–120 m, low airspace 0–500 m or all heights. Heights above sea level use Home Assistant's elevation setting. | Drone |
| Data sources | Fintraffic ANS (NOTAMs and AIP) and Traficom (UAS zones). Nothing is fetched from a source turned off. | Both |
| Aircraft and helicopters | adsb.fi (open network, every 15 s), your own receiver (every 5 s) or off. Aircraft within the radius are shown. | adsb.fi |
| Your receiver's address | Only for your own receiver: the address of its `aircraft.json` (readsb, dump1090-fa, tar1090), such as `http://192.168.1.20:8080/data/aircraft.json`. | |
| Announced drone flights | Show the drone flights announced in Fintraffic Sky within the radius. Updated every 5 minutes. | Off |
| Bird observations | Show recent bird observations from laji.fi within the radius. Updated every 30 minutes. | Off |
| laji.fi access token | Needed for bird observations. It is checked when you save. | |
| Days of bird observations | How many days back observations are shown, 1–30. | 7 |

> [!TIP]
> **Get your free laji.fi access token in 2 minutes**
>
> 1. Open **[api.laji.fi → Register as an API user](https://api.laji.fi/openapi#/API%20user/ApiUsersController_register)**. The page opens at the right spot.
> 2. In the box under **Request body**, replace the sample address `enter-your-email-here-and-press-execute@email.com` with **your own email address**, keeping the quotes:
>    ```json
>    {
>      "email": "your.name@example.com"
>    }
>    ```
> 3. Press the blue **Execute** button below the box.
> 4. The token arrives in your email within a few minutes (check the spam folder too). It is a long string of letters and numbers.
> 5. In Home Assistant, open **Settings → Devices & services → Suomen ilmatila → Configure**, turn on **Bird observations** and paste the token into **laji.fi access token**. Save.
>
> Lost the token? Do the same again: you get a new one, and the old one keeps working.
>
> The token is stored in Home Assistant only, sent to laji.fi in a request header and never shown in diagnostics or logs.

Change the settings later in **Configure**, or move the location with **Reconfigure**. The size of the area is there too: open **Settings → Devices & services → Suomen ilmatila → Configure** and resize the circle on the map (1–100 km). The card editor has a link to it under **Location**. Entity ids and history are kept. Add another location, such as a summer cottage, by adding the integration again (**Settings → Devices & services → Add integration → Suomen ilmatila**). Then add a second card and choose the new place under **Location** in the card editor.

## Entities

Entity ids of the first location are `…fi_airspace_<key>`, those of other locations `…fi_airspace_<name>_<key>`.

| Entity | State | Attributes |
| --- | --- | --- |
| `sensor.fi_airspace_status` | `free`, `caution` or `restricted` | `reason`, `valid_until`, `color_code` |
| `binary_sensor.fi_airspace_restricted_at_home` | on when restricted at your place | `active_restrictions` |
| `sensor.fi_airspace_active_zones_count` | number of areas in force within the radius | `zones` (name, type, heights, distance, validity, message) |
| `sensor.fi_airspace_notams_count` | number of NOTAMs near you | `notams` (id, text, validity) |
| `sensor.fi_airspace_nearest_restriction` | name of the nearest restricting area | `distance_km`, `zone_type`, `lower`, `upper`, `until` |
| `sensor.fi_airspace_nearest_restriction_distance` | distance in km | |
| `sensor.fi_airspace_geojson` | time of the map data | `geojson`, for the map card |
| `sensor.fi_airspace_last_updated` | time of the last update | `adapters_status` per source |
| `sensor.fi_airspace_aircraft_count` | aircraft within the radius (not on the ground) | `helicopters`, `aircraft` (the 40 nearest with type, `country`, altitude, `vertical_rate_ms`, `selected_altitude_m`, `wind_speed_ms`, `wind_bearing`, `outside_temperature_c`, speed, route and track) |
| `sensor.fi_airspace_nearest_aircraft` | callsign or registration of the nearest aircraft | `kind`, `type`, `registration`, `country`, `altitude_m`, `speed_kmh`, `distance_km`, `route` |
| `binary_sensor.fi_airspace_drone_flying` | on while an announced drone flight is under way within the radius (announced drone flights turned on) | `count`, `nearest_km`, `flights` |
| `sensor.fi_airspace_drone_flights` | announced drone flights whose area reaches inside the radius, under way or starting within 24 hours | `active` (how many are under way), `flights` (status, start, end, highest altitude, drone model, reason, distance and area) |
| `sensor.fi_airspace_bird_observations` | bird observations within the radius in the chosen days | `species_count`, `species` (by species: observations, individuals, latest), `observations` (the 100 latest with species, count, date, place, distance and licence), `days` |
| `sensor.fi_airspace_latest_bird` | species of the latest observation, in Home Assistant's language | `scientific_name`, `taxon`, `count`, `date`, `municipality`, `distance_km`, `bearing`, `license` |

The aircraft sensors are there when aircraft are turned on, the drone flight sensors when announced drone flights are turned on, and the bird sensors when bird observations are turned on. When adsb.fi, your receiver, Fintraffic Sky or laji.fi cannot be reached, only the sensors of that source become unavailable.

The large attributes are left out of the recorder, so they do not grow your database.

## Dashboard cards

The cards come with the integration. Add them with **Add card** and search for *Suomen ilmatila*, or as a manual card:

```yaml
type: custom:fi-airspace-card
```

```yaml
type: custom:fi-airspace-status-card
```

Map card options (all optional; the visual editor has them too):

| Option | Default | |
| --- | --- | --- |
| `device_id` | first location | the location to show |
| `title` | location name | |
| `show_map`, `show_list`, `legend` | `true` | |
| `list_count` | `20` | areas in the list |
| `zones_open` | `false` | areas list open when the page opens; tap the heading to open or close a list |
| `map_aspect_ratio` | `4:3` | map shape: `4:3`, `16:9`, `1:1`, `3:4` (tall) or `2:1` |
| `map_zoom` | fits the radius | |
| `map_theme` | `auto` | `auto`, `light` or `dark` |
| `touch_pan` | `one_finger` | moving the map on a phone: `one_finger`, or `two_fingers` so that one finger scrolls the page |
| `tile_url` | OpenStreetMap | your own tile server |
| `show_zones` | `true` | the areas on the map |
| `show_aircraft` | `true` | aircraft on the map and in the list |
| `show_planes`, `show_helicopters`, `show_other_aircraft` | `true` | which kinds to show; *other* is gliders, balloons, ultralights and drones |
| `aircraft_max_altitude` | all | show only aircraft below this many metres |
| `show_trails` | `true` | flight tracks coloured by altitude |
| `trail_minutes` | `15` | track length, 1–15 minutes |
| `show_routes` | `true` | the selected aircraft's planned route |
| `aircraft_labels` | `auto` | names on the map: `auto` (up to 12 aircraft), `always` or `never` |
| `show_aircraft_list` | `true` | the aircraft list under the map |
| `aircraft_count` | `10` | aircraft in the list |
| `aircraft_open` | `false` | aircraft list open when the page opens |
| `show_flights` | `true` | announced drone flights on the map and in their own list (when they are turned on in the integration) |
| `flight_count` | `10` | drone flights in the list |
| `flights_open` | `false` | drone flight list open when the page opens |
| `show_birds` | `true` | bird observations on the map and the species list (when they are turned on in the integration) |
| `bird_count` | `10` | species in the bird list |
| `birds_open` | `false` | bird list open when the page opens |

With a kind or altitude filter the list heading shows how many are shown of all within the radius, for example *1 / 5*. The aircraft options are under their own heading in the visual editor.

On the map each aircraft points the way it flies and is coloured by altitude: red and orange low, green around 2 km, blue and violet at cruising level. Tap one to see its details and the planned route, drawn as a dashed line to the destination.

<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-fi-airspace/main/images/aircraft-list.png" alt="Aircraft list with climb, descent and level flight icons, country flags, and one aircraft's details" width="420"></p>

The icon before an aircraft's name tells what it is doing: taking off means climbing, landing means descending and a plain aeroplane means level flight (less than 1 m/s up or down). It is left out when the aircraft does not send its vertical speed. The flag before the name is the country where the aircraft is registered, worked out from its ICAO address, so it can differ from the airline's or the departure country. The flags in the route are the airports' countries.

On a phone, **one finger** moves the map and two fingers zoom it. The page does not scroll when you swipe on the map, so scroll it from beside the map or from another card. If you would rather scroll the page over the map, set **Moving the map on a phone** to *Two fingers* in the card editor (`touch_pan: two_fingers`): then two fingers move and zoom the map and one finger scrolls the page. The **full screen** button opens the map over the whole screen, where one finger always moves it and a tap shows the aircraft's, area's or bird's details on the map; close it with ✕. With a mouse, drag to move and use **+ / −**, double-click or Ctrl + mouse wheel to zoom. The target button goes back to the area.

Announced drone flights are purple areas with a drone in the middle: a solid edge when the flight is under way, a dashed one when it is still to come. Tap one to see its time, height and reason.

<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-fi-airspace/main/images/drone-flights.png" alt="List of announced drone flights: aerial filming under way 800 m away with its details, and a flight announced for later the same day" width="420"></p>

They are off by default. Turn on **Announced drone flights** in **Settings → Devices & services → Suomen ilmatila → Configure** for each location: the card's own switch only hides or shows them.

Bird observations are small bird markers, darker green the newer they are. Tap one, or a species in the list, to highlight all observations of that species and see the latest ones with a link to the species on laji.fi.

Two ready dashboards are in [`dashboards/`](dashboards): [`overview.yaml`](dashboards/overview.yaml) (status, a banner by state, map) and [`details.yaml`](dashboards/details.yaml) (all sensors, NOTAM texts and links to the official services). Paste one into a manual card or into **Edit dashboard → ⋮ → Raw configuration editor**.

## Automations

Each automation is a blueprint. Import one with its button, then create an automation from it in **Settings → Automations & scenes → Blueprints**.

### Restricted at home

A notification when a prohibited or restricted area starts covering your location, with the reason and how long it lasts. It stays quiet when Home Assistant starts and on unavailable values.

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-fi-airspace%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffi_airspace%2Fhome_restriction.yaml) · [home_restriction.yaml](blueprints/automation/fi_airspace/home_restriction.yaml)

### Daily briefing

A message at the time you choose with the status, the number of areas and NOTAMs. You can skip it on days with no areas.

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-fi-airspace%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffi_airspace%2Fdaily_briefing.yaml) · [daily_briefing.yaml](blueprints/automation/fi_airspace/daily_briefing.yaml)

### New restriction nearby

A notification from the `fi_airspace_new_restriction` event when a NOTAM sets up a new restricted area within a distance you choose.

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-fi-airspace%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffi_airspace%2Fnew_restriction.yaml) · [new_restriction.yaml](blueprints/automation/fi_airspace/new_restriction.yaml)

### Helicopter or low aircraft nearby

A notification from the `fi_airspace_aircraft_nearby` event when a new aircraft of the kinds you choose (helicopters by default) comes within a distance and below an altitude you set. It can always tell you about an aircraft squawking an emergency. The notification opens the aircraft on adsb.fi.

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-fi-airspace%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffi_airspace%2Faircraft_nearby.yaml) · [aircraft_nearby.yaml](blueprints/automation/fi_airspace/aircraft_nearby.yaml)

### Drone flight announced nearby

A notification from the `fi_airspace_drone_flight` event when someone announces a drone flight within the radius, when an announced flight starts, or both. You can also set a shorter distance.

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-fi-airspace%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffi_airspace%2Fdrone_flight.yaml) · [drone_flight.yaml](blueprints/automation/fi_airspace/drone_flight.yaml)

### New bird species nearby

A notification from the `fi_airspace_bird_species` event when a bird species that was not among the observations of the chosen days is reported within a distance you set. You can limit it to species you name, in Finnish, Swedish, English or Latin, such as *merikotka* or *Haliaeetus albicilla*. The notification opens the species on laji.fi.

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-fi-airspace%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffi_airspace%2Fbird_species.yaml) · [bird_species.yaml](blueprints/automation/fi_airspace/bird_species.yaml)

### Plain YAML

The same automations as editable YAML are in [`automations/airspace_alerts.yaml`](automations/airspace_alerts.yaml). For example:

```yaml
triggers:
  - trigger: event
    event_type: fi_airspace_new_restriction
conditions:
  - condition: template
    value_template: "{{ trigger.event.data.dist_km | float(99) <= 20 }}"
actions:
  - action: notify.notify
    data:
      title: "Uusi ilmatilarajoitus: {{ trigger.event.data.name }}"
      message: >-
        {{ trigger.event.data.location }}: {{ trigger.event.data.dist_km }} km,
        {{ trigger.event.data.lower }}–{{ trigger.event.data.upper }}.
```

## Data sources

| Source | What | Updated | Polled |
| --- | --- | --- | --- |
| [Traficom](https://www.traficom.fi/fi/liikenne/ilmailu/miehittamaton-ilmailu) | UAS geographical zones (ED-269) | when Traficom changes them | every 6 hours |
| [Fintraffic ANS, ais.fi](https://www.ais.fi/) | NOTAM bulletin | continuously | every 15 minutes, only when it changed |
| Fintraffic ANS, eAIP | ENR 5.1 areas and AIP supplements | AIRAC cycle | daily |
| [adsb.fi](https://adsb.fi) open data API | aircraft positions from a community ADS-B network | continuously | every 15 seconds, one request per location, at least 3 seconds apart |
| Your own ADS-B receiver | `aircraft.json` of readsb, dump1090-fa or tar1090 | every second | every 5 seconds |
| [Fintraffic Sky](https://sky.fintraffic.fi) public map | drone flights announced by their pilots | continuously | every 5 minutes, once for all locations |
| [laji.fi](https://laji.fi) data warehouse API, Finnish Biodiversity Information Facility | bird observations reported by birdwatchers and researchers, with coordinates accurate to 1 km or better | the same day | every 30 minutes, one request per location |
| [Virtual Radar Server standing data](https://github.com/vradarserver/standing-data) | flight routes and airports (CC0) | community maintained | when a new callsign appears, cached for a day |

Aircraft data: [adsb.fi](https://adsb.fi). Its open data is free for personal, non-commercial use only. The routes are what airlines have flown under a callsign before, so a route that does not fit the aircraft's position is not shown.

Announced drone flights: [Fintraffic Sky](https://sky.fintraffic.fi). They are read the way its public map reads them, without logging in. Fintraffic has not published this as an API, so it can change or stop working without notice. The answer also holds the pilots' names and phone numbers: the integration drops them as soon as it reads the answer, and removes them from the free texts. Only flights that have been announced are shown, and most drone flights need no announcement.

Bird observations: [laji.fi](https://laji.fi) / Finnish Biodiversity Information Facility (FinBIF). Each observation carries its own licence, CC BY 4.0 or CC BY-NC 4.0, shown in its `license` attribute; credit laji.fi when you share them. Observer names are not fetched. Sensitive species are coarsened or hidden by laji.fi itself, and observations less accurate than 1 km are left out.

Details of the endpoints are in [docs/sources.md](docs/sources.md). The NOTAM and AIP parsing is based on [jesmak/finnish_airspace](https://github.com/jesmak/finnish_airspace) (MIT), see [NOTICE](NOTICE). The flags are from [country-flag-icons](https://gitlab.com/catamphetamine/country-flag-icons) (MIT).

## Troubleshooting

- **Status is unknown or the sensors are unavailable.** A source could not be reached. `sensor.fi_airspace_last_updated` shows each source in `adapters_status` (`ok`, `stale`, `error`). The last good data is used while a source is down. A slow or failing source does not hold up the others or Home Assistant's start: aircraft, birds and drone flights that take longer than 10 seconds appear when they arrive.
- **An area is shown but the status stays free.** The area starts above your height band, or it is not in force right now. Choose *Low airspace* or *All heights* in **Configure** if you need them.
- **Heights look wrong.** Heights above sea level are compared with Home Assistant's elevation (**Settings → System → General**).
- **No aircraft are shown.** `sensor.fi_airspace_aircraft_count` is unavailable when adsb.fi or your receiver cannot be reached. Aircraft on the ground and positions older than a minute are left out. With your own receiver, open the `aircraft.json` address in a browser on the same network to check it.
- **An aircraft has no selected altitude, wind or temperature.** Not every aircraft sends them. The row is then left out.
- **An aircraft has no route.** Not every callsign is in the public route data, and private and military flights usually are not.
- **No drone flights.** If the card has no drone flight list at all, turn on **Announced drone flights** in **Configure** for that location. An empty list is normal: often none are announced within the radius. If `sensor.fi_airspace_drone_flights` is unavailable, Fintraffic Sky could not be read: the log shows the reason.
- **No bird observations.** `sensor.fi_airspace_bird_observations` is unavailable when laji.fi cannot be reached. It is tried again after 5 minutes. If laji.fi refuses the token, the log says so: enter a new token in **Configure**. In winter and in sparsely watched places there can simply be few observations; try more days or a larger radius.
- **The card is not found.** Clear the browser cache or reload the page after updating.

When you [report a problem](https://github.com/PilcQ/ha-fi-airspace/issues), attach the diagnostics file: **Settings → Devices & services → Suomen ilmatila → ⋮ → Download diagnostics**. Your location is removed from it.

## Removal

1. Remove the cards from your dashboards, and automations made from the blueprints.
2. Go to **Settings → Devices & services → Suomen ilmatila** and choose **Delete** from the menu (⋮) of each location.
3. Remove the integration in the Marketplace, or delete `config/custom_components/fi_airspace` if you installed it manually.
4. Restart Home Assistant.

## Contributing

Issues and pull requests are welcome. Run the tests with `pip install -r requirements_test.txt && pytest`.

## Support

More integrations and phone apps for Finland: [KulppaLabs](https://www.kulppalabs.fi/home-assistant/).

If this integration helps you fly safely, you can support its development:

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/pilcq)

- Questions and bugs: [GitHub issues](https://github.com/PilcQ/ha-fi-airspace/issues)
- Data: Traficom (UAS geographical zones) and Fintraffic ANS (ais.fi NOTAMs and eAIP). Card map: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL. This integration is not affiliated with Traficom or Fintraffic.
