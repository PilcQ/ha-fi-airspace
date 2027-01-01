/**
 * Suomen ilmatila – dashboard cards for the fi_airspace integration:
 * https://github.com/PilcQ/ha-fi-airspace
 *
 * - custom:fi-airspace-card         map of the zones, nearby aircraft, drone flights and bird observations, lists and each one's details
 * - custom:fi-airspace-status-card  a compact tile: free / caution / restricted and the nearest restriction
 */

const CARD_VERSION = "0.8.2";
const DOMAIN = "fi_airspace";

export const COLORS = {
  prohibited: "#d32f2f",
  restricted: "#e64a19",
  uas: "#f9a825",
  conditional: "#43a047",
  danger: "#757575",
};
const FLIGHT_COLOR = "#8e24aa";
const SEVERITY = { prohibited: 3, authorisation: 2, conditional: 1, info: 1 };
const STATUS_COLORS = { free: "#2e7d32", caution: "#f9a825", restricted: "#c62828" };
const STATUS_ICONS = { free: "mdi:airplane-check", caution: "mdi:airplane-alert", restricted: "mdi:airplane-off" };

const STRINGS = {
  en: {
    title: "Airspace",
    free: "Free", caution: "Caution", restricted: "Restricted", unknown: "Unknown",
    free_long: "No active restrictions within the radius.",
    restricted_long: "An active restriction covers this location. Flying needs a permit.",
    caution_long: "Restrictions nearby. Check the heights and rules before flying.",
    items: "{n} areas", none: "No areas in force or starting within a day.",
    in_force: "in force", until: "until {t}", from: "from {t}", always: "always",
    heights: "Heights", period: "Period", distance: "Distance", type: "Type", source: "Source", notams: "NOTAM",
    inside: "here",
    nearest: "Nearest restriction", zones: "Active areas", notam_count: "NOTAMs", valid_until: "Until",
    kind_prohibited: "Prohibited", kind_restricted: "Restricted", kind_uas: "UAS zone",
    kind_conditional: "Allowed with conditions", kind_danger: "Danger area",
    type_P: "Prohibited area", type_R: "Restricted area", type_D: "Danger area", type_UAS: "UAS zone",
    new: "NEW", no_device: "Suomen ilmatila integration not found. Add it first.",
    disclaimer: "For guidance only. Check Fintraffic and Traficom before flying.",
    link_ais: "NOTAM bulletin on ais.fi", link_uas: "Fintraffic Sky map",
    zoom_in: "Zoom in", zoom_out: "Zoom out", recenter: "Back to the area", fullscreen: "Full screen", close: "Close",
    zones_list: "Areas nearby", show_more: "Show", show_less: "Hide",
    aircraft: "Aircraft nearby", aircraft_none: "No aircraft within the radius right now.",
    aircraft_off: "Aircraft data is not available right now.",
    ac_plane: "Aeroplane", ac_helicopter: "Helicopter", ac_glider: "Glider", ac_balloon: "Balloon",
    ac_ultralight: "Ultralight", ac_drone: "Drone", ac_other: "Aircraft",
    altitude: "Altitude", speed: "Speed", route: "Route", registration: "Registration", vrate: "Vertical speed",
    squawk: "Squawk", on_ground: "on the ground", emergency: "Emergency", military: "military",
    climbing: "climbing", descending: "descending", level: "level", heading: "Heading", country: "Registered in", selected_alt: "Selected altitude",
    wind: "Wind at its altitude", oat: "Outside temperature",
    link_track: "Track on adsb.fi", alt_scale: "Altitude", route_note: "Planned route from public data, may differ.",
    attr_adsbfi: "Aircraft", attr_receiver: "Aircraft: own receiver", aircraft_short: "Aircraft",
    birds: "Bird observations nearby", birds_none: "No bird observations within the radius in the chosen days.",
    birds_off: "Bird observations are not available right now. Check the laji.fi access token.",
    bird_obs: "{n} observations", bird_ind: "{n} birds", bird_latest: "Latest", scientific: "Scientific name",
    bird_where: "Where", link_taxon: "Species on laji.fi", attr_birds: "Birds", birds_short: "Bird species",
    today: "today", yesterday: "yesterday", days_ago: "{n} d ago",
    flights: "Announced drone flights", flights_none: "No drone flights announced within the radius right now or in the next 24 hours.",
    flights_off: "Drone flight announcements are not available right now.", kind_flight: "Drone flight", flights_short: "Drone flights", attr_flights: "Drone flights",
    fs_activated: "Activated", fs_announced: "Announced", fs_provisional: "Provisional", fs_self_declared: "Self-declared",
    flight_now: "NOW", reason: "Reason", status_label: "Status", drone_model: "Drone", above_ground: "above ground", up_to: "up to {a}",
    "aerial filming": "Aerial filming", surveillance: "Surveillance",
  },
  fi: {
    title: "Ilmatila",
    free: "Vapaa", caution: "Huomio", restricted: "Rajoitettu", unknown: "Tuntematon",
    free_long: "Ei aktiivisia rajoituksia säteellä.",
    restricted_long: "Sijainnissa on voimassa rajoitus. Lennättäminen vaatii luvan.",
    caution_long: "Lähistöllä on rajoituksia. Tarkista korkeudet ja ohjeet ennen lentoa.",
    items: "{n} aluetta", none: "Ei voimassa olevia tai vuorokauden sisällä alkavia alueita.",
    in_force: "voimassa", until: "{t} asti", from: "alkaa {t}", always: "aina",
    heights: "Korkeudet", period: "Voimassa", distance: "Etäisyys", type: "Tyyppi", source: "Lähde", notams: "NOTAM",
    inside: "tässä",
    nearest: "Lähin rajoitus", zones: "Aktiiviset alueet", notam_count: "NOTAMit", valid_until: "Asti",
    kind_prohibited: "Kielto", kind_restricted: "Rajoitus", kind_uas: "UAS-vyöhyke",
    kind_conditional: "Sallittu ehdoin", kind_danger: "Vaara-alue",
    type_P: "Kieltoalue", type_R: "Rajoitusalue", type_D: "Vaara-alue", type_UAS: "UAS-vyöhyke",
    new: "UUSI", no_device: "Suomen ilmatila -integraatiota ei löytynyt. Lisää se ensin.",
    disclaimer: "Suuntaa antava. Tarkista Fintrafficin ja Traficomin tiedot ennen lentoa.",
    link_ais: "NOTAM-bulletiini (ais.fi)", link_uas: "Fintraffic Sky -kartta",
    zoom_in: "Lähennä", zoom_out: "Loitonna", recenter: "Takaisin alueeseen", fullscreen: "Koko näyttö", close: "Sulje",
    zones_list: "Alueet lähellä", show_more: "Näytä", show_less: "Piilota",
    aircraft: "Lentokoneet lähellä", aircraft_none: "Säteellä ei ole juuri nyt lentokoneita.",
    aircraft_off: "Lentokonetietoja ei juuri nyt saada.",
    ac_plane: "Lentokone", ac_helicopter: "Helikopteri", ac_glider: "Purjelentokone", ac_balloon: "Kuumailmapallo",
    ac_ultralight: "Ultrakevyt", ac_drone: "Lennokki", ac_other: "Ilma-alus",
    altitude: "Korkeus", speed: "Nopeus", route: "Reitti", registration: "Rekisteritunnus", vrate: "Pystynopeus",
    squawk: "Transponderikoodi", on_ground: "maassa", emergency: "Hätätilanne", military: "sotilas",
    climbing: "nousee", descending: "laskee", level: "vaakalento", heading: "Suunta", country: "Rekisteröintimaa", selected_alt: "Valittu korkeus",
    wind: "Tuuli korkeudella", oat: "Ulkolämpötila",
    link_track: "Lentorata adsb.fi:ssä", alt_scale: "Korkeus", route_note: "Suunniteltu reitti julkisesta aineistosta, voi poiketa.",
    attr_adsbfi: "Koneet", attr_receiver: "Koneet: oma vastaanotin", aircraft_short: "Koneita",
    birds: "Lintuhavainnot lähellä", birds_none: "Säteellä ei ole lintuhavaintoja valittuina päivinä.",
    birds_off: "Lintuhavaintoja ei juuri nyt saada. Tarkista laji.fi-avain.",
    bird_obs: "{n} havaintoa", bird_ind: "{n} yks.", bird_latest: "Uusin", scientific: "Tieteellinen nimi",
    bird_where: "Missä", link_taxon: "Laji laji.fi:ssä", attr_birds: "Linnut", birds_short: "Lintulajeja",
    today: "tänään", yesterday: "eilen", days_ago: "{n} pv sitten",
    flights: "Droonien lennätysilmoitukset", flights_none: "Säteellä ei ole lennätysilmoituksia nyt eikä seuraavan vuorokauden aikana.",
    flights_off: "Lennätysilmoituksia ei juuri nyt saada.", kind_flight: "Droonilento", flights_short: "Droonilentoja", attr_flights: "Droonilennot",
    fs_activated: "Aktivoitu", fs_announced: "Ilmoitettu", fs_provisional: "Alustava", fs_self_declared: "Itse ilmoitettu",
    flight_now: "NYT", reason: "Syy", status_label: "Tila", drone_model: "Drooni", above_ground: "maasta", up_to: "enintään {a}",
    "aerial filming": "Ilmakuvaus", surveillance: "Valvonta",
  },
  sv: {
    title: "Luftrum",
    free: "Fritt", caution: "Observera", restricted: "Begränsat", unknown: "Okänt",
    free_long: "Inga aktiva begränsningar inom radien.",
    restricted_long: "En aktiv begränsning gäller här. Flygning kräver tillstånd.",
    caution_long: "Begränsningar i närheten. Kontrollera höjder och regler innan du flyger.",
    items: "{n} områden", none: "Inga områden i kraft eller som börjar inom ett dygn.",
    in_force: "i kraft", until: "till {t}", from: "från {t}", always: "alltid",
    heights: "Höjder", period: "Period", distance: "Avstånd", type: "Typ", source: "Källa", notams: "NOTAM",
    inside: "här",
    nearest: "Närmaste begränsning", zones: "Aktiva områden", notam_count: "NOTAM", valid_until: "Till",
    kind_prohibited: "Förbjudet", kind_restricted: "Begränsat", kind_uas: "UAS-zon",
    kind_conditional: "Tillåtet med villkor", kind_danger: "Farligt område",
    type_P: "Förbjudet område", type_R: "Restriktionsområde", type_D: "Farligt område", type_UAS: "UAS-zon",
    new: "NY", no_device: "Integrationen Suomen ilmatila hittades inte. Lägg till den först.",
    disclaimer: "Endast vägledande. Kontrollera Fintraffic och Traficom innan du flyger.",
    link_ais: "NOTAM-bulletin (ais.fi)", link_uas: "Fintraffic Sky-karta",
    zoom_in: "Zooma in", zoom_out: "Zooma ut", recenter: "Tillbaka till området", fullscreen: "Helskärm", close: "Stäng",
    zones_list: "Områden i närheten", show_more: "Visa", show_less: "Dölj",
    aircraft: "Flygplan i närheten", aircraft_none: "Inga flygplan inom radien just nu.",
    aircraft_off: "Flygplansdata är inte tillgänglig just nu.",
    ac_plane: "Flygplan", ac_helicopter: "Helikopter", ac_glider: "Segelflygplan", ac_balloon: "Ballong",
    ac_ultralight: "Ultralätt", ac_drone: "Drönare", ac_other: "Luftfartyg",
    altitude: "Höjd", speed: "Fart", route: "Rutt", registration: "Registrering", vrate: "Vertikal fart",
    squawk: "Transponderkod", on_ground: "på marken", emergency: "Nödläge", military: "militär",
    climbing: "stiger", descending: "sjunker", level: "plan flygning", heading: "Kurs", country: "Registreringsland", selected_alt: "Vald höjd",
    wind: "Vind på höjden", oat: "Utetemperatur",
    link_track: "Flygbana på adsb.fi", alt_scale: "Höjd", route_note: "Planerad rutt från öppna data, kan avvika.",
    attr_adsbfi: "Flygplan", attr_receiver: "Flygplan: egen mottagare", aircraft_short: "Flygplan",
    birds: "Fågelobservationer i närheten", birds_none: "Inga fågelobservationer inom radien under de valda dagarna.",
    birds_off: "Fågelobservationer är inte tillgängliga just nu. Kontrollera laji.fi-nyckeln.",
    bird_obs: "{n} observationer", bird_ind: "{n} individer", bird_latest: "Senaste", scientific: "Vetenskapligt namn",
    bird_where: "Var", link_taxon: "Arten på laji.fi", attr_birds: "Fåglar", birds_short: "Fågelarter",
    today: "i dag", yesterday: "i går", days_ago: "för {n} d sedan",
    flights: "Anmälda drönarflygningar", flights_none: "Inga drönarflygningar anmälda inom radien nu eller under det närmaste dygnet.",
    flights_off: "Drönaranmälningar är inte tillgängliga just nu.", kind_flight: "Drönarflygning", flights_short: "Drönarflygningar", attr_flights: "Drönarflygningar",
    fs_activated: "Aktiverad", fs_announced: "Anmäld", fs_provisional: "Preliminär", fs_self_declared: "Egen anmälan",
    flight_now: "NU", reason: "Orsak", status_label: "Status", drone_model: "Drönare", above_ground: "över marken", up_to: "högst {a}",
    "aerial filming": "Flygfotografering", surveillance: "Övervakning",
  },
};

export function lang(hass) {
  const l = (hass?.locale?.language || hass?.language || "en").slice(0, 2);
  return STRINGS[l] ? l : "en";
}

export function t(l, key, vars = {}) {
  const s = STRINGS[l]?.[key] ?? STRINGS.en[key] ?? key;
  return s.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
}

function esc(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
}

/** The colour group of a zone: by restriction for drone zones, by type for P/R/D. */
export function colorKey(p) {
  if (p.restriction === "prohibited") return "prohibited";
  if (p.type === "UAS") return p.restriction === "conditional" ? "conditional" : "uas";
  if (p.type === "D" || p.restriction === "info") return "danger";
  return "restricted";
}

export function zoneColor(p) {
  return COLORS[colorKey(p)];
}

/** Locations of the integration, found by the entities' translation keys. */
export function findLocations(hass) {
  const found = [];
  for (const entry of Object.values(hass?.entities || {})) {
    if (entry.platform !== DOMAIN || !entry.device_id) continue;
    if (entry.translation_key === "status" && !found.includes(entry.device_id)) found.push(entry.device_id);
  }
  return found;
}

/** A device's entities by translation key: { status: "sensor.x", ... }. */
export function discover(hass, deviceId) {
  const found = {};
  for (const entry of Object.values(hass?.entities || {})) {
    if (entry.platform !== DOMAIN || entry.device_id !== deviceId) continue;
    if (entry.translation_key) found[entry.translation_key] = entry.entity_id;
  }
  return found;
}

/** Everything the cards show, read from the entities' states. Missing parts are empty, never invented. */
export function readData(hass, ents) {
  const st = (key) => hass?.states?.[ents[key]];
  const status = st("status");
  const geo = st("geojson")?.attributes?.geojson || null;
  const features = Array.isArray(geo?.features) ? geo.features : [];
  const center = geo?.properties?.center;
  const nearest = st("nearest_restriction");
  const ok = (s) => s && s.state !== "unavailable" && s.state !== "unknown";
  return {
    status: ok(status) ? status.state : "unknown",
    reason: status?.attributes?.reason || null,
    validUntil: status?.attributes?.valid_until || null,
    zones: st("active_zones_count")?.attributes?.zones || [],
    activeCount: ok(st("active_zones_count")) ? Number(st("active_zones_count").state) : null,
    notams: st("notams_count")?.attributes?.notams || [],
    notamCount: ok(st("notams_count")) ? Number(st("notams_count").state) : null,
    nearest: ok(nearest) ? { name: nearest.state, ...nearest.attributes } : null,
    features,
    lat: Array.isArray(center) ? Number(center[1]) : Number(hass?.config?.latitude),
    lon: Array.isArray(center) ? Number(center[0]) : Number(hass?.config?.longitude),
    radius: Number(geo?.properties?.radius_km) || 15,
    updated: geo?.properties?.updated || null,
    // Aircraft: only when the sensor is there and up to date, never the last known positions.
    hasAircraft: Boolean(ents.aircraft_count),
    aircraftOk: ok(st("aircraft_count")),
    aircraft: ok(st("aircraft_count")) ? st("aircraft_count").attributes?.aircraft || [] : [],
    aircraftCount: ok(st("aircraft_count")) ? Number(st("aircraft_count").state) : null,
    aircraftSource: st("aircraft_count")?.attributes?.source || null,
    // Announced drone flights: the sensor lists only those whose area reaches inside the radius.
    hasFlights: Boolean(ents.drone_flights),
    flightsOk: ok(st("drone_flights")),
    flights: ok(st("drone_flights")) ? st("drone_flights").attributes?.flights || [] : [],
    flightCount: ok(st("drone_flights")) ? Number(st("drone_flights").state) : null,
    hasBirds: Boolean(ents.bird_observations),
    birdsOk: ok(st("bird_observations")),
    birds: ok(st("bird_observations")) ? st("bird_observations").attributes?.observations || [] : [],
    birdSpecies: ok(st("bird_observations")) ? st("bird_observations").attributes?.species || [] : [],
    birdCount: ok(st("bird_observations")) ? Number(st("bird_observations").state) : null,
  };
}

// --- Aircraft ------------------------------------------------------------------

/** Altitude colour stops: metres -> hue. Low is red/orange, high blue/violet, like flight trackers. */
const ALT_STOPS = [[0, 20], [300, 35], [600, 50], [1000, 70], [2000, 100], [3000, 140], [6000, 200], [9000, 240], [12000, 290]];
export const GROUND_COLOR = "#8d8d8d";

/** The colour of an altitude in metres; grey on the ground or when not known. */
export function altColor(m, onGround = false) {
  if (onGround || m == null || !Number.isFinite(Number(m))) return GROUND_COLOR;
  const a = Math.max(0, Number(m));
  let hue = ALT_STOPS[ALT_STOPS.length - 1][1];
  for (let i = 1; i < ALT_STOPS.length; i++) {
    const [m1, h1] = ALT_STOPS[i];
    if (a <= m1) {
      const [m0, h0] = ALT_STOPS[i - 1];
      hue = h0 + ((a - m0) / (m1 - m0)) * (h1 - h0);
      break;
    }
  }
  // Whole 5° steps so that a trail of similar heights joins into one line.
  return `hsl(${Math.round(hue / 5) * 5}, 85%, 45%)`;
}

const ALT_GRADIENT = `linear-gradient(90deg, ${ALT_STOPS.map(([m], i) => `${altColor(m)} ${Math.round((i / (ALT_STOPS.length - 1)) * 100)}%`).join(", ")})`;

/** Name shown for an aircraft: callsign, registration or the ICAO address. */
export function acLabel(a) {
  return a.callsign || a.registration || String(a.hex || "").toUpperCase();
}

const ICON_PLANE =
  "M12 1.5c.8 0 1.3.9 1.3 2v5.3l8.2 4.9v2.1l-8.2-2.5v5.2l2.3 1.7v1.6L12 21l-3.6.8v-1.6l2.3-1.7v-5.2l-8.2 2.5v-2.1l8.2-4.9V3.5c0-1.1.5-2 1.3-2z";
const ICON_HELI =
  "M12 5.5c2 0 3.4 2 3.4 4.6 0 1.8-.8 3.3-2 4.1V20h1.8v1.5H8.8V20h1.8v-5.8c-1.2-.8-2-2.3-2-4.1C8.6 7.5 10 5.5 12 5.5z";
const ICON_GLIDER = "M12 3c.6 0 1 .6 1 1.4V9l10 1.6v1.6L13 12.4V18l2.5 1.6V21H8.5v-1.4L11 18v-5.6L1 12.2v-1.6L11 9V4.4C11 3.6 11.4 3 12 3z";
const ICON_BALLOON = "M12 2a7 7 0 0 1 7 7c0 4-4 7.5-5.5 9h-3C9 16.5 5 13 5 9a7 7 0 0 1 7-7zm-2 17.5h4V22h-4z";

/** The marker of one aircraft as SVG: pointed the way it flies, filled with its altitude colour. */
export function acIcon(a) {
  const color = altColor(a.altitude_m, a.on_ground);
  const rotate = Number.isFinite(Number(a.track)) && a.kind !== "balloon" ? ` transform="rotate(${Math.round(Number(a.track))} 12 12)"` : "";
  const shape = { helicopter: ICON_HELI, glider: ICON_GLIDER, balloon: ICON_BALLOON }[a.kind] || ICON_PLANE;
  const rotor = a.kind === "helicopter"
    ? '<circle class="disc" cx="12" cy="10" r="9.5"/><path class="rotor" d="M5.3 3.3l13.4 13.4M18.7 3.3L5.3 16.7"/>'
    : "";
  // The rotor goes under the body, so the cabin and tail stay easy to see.
  return `<svg viewBox="0 0 24 24"><g${rotate}>${rotor}<path class="body" d="${shape}" fill="${color}"/></g></svg>`;
}

// Slower than this (about 200 ft/min) is level flight: a cruising aircraft's rate wobbles a little.
const LEVEL_MS = 1;

/** "climbing", "descending" or "level"; null on the ground or when the vertical speed is not known. */
export function flightPhase(a) {
  if (a.on_ground || a.vertical_rate_ms == null || !Number.isFinite(Number(a.vertical_rate_ms))) return null;
  const ms = Number(a.vertical_rate_ms);
  return Math.abs(ms) < LEVEL_MS ? "level" : ms > 0 ? "climbing" : "descending";
}

// Material Design Icons: airplane-takeoff, airplane-landing and airplane.
const PHASE_ICONS = {
  climbing: "M2.5,19H21.5V21H2.5V19M22.07,9.64C21.86,8.84 21.03,8.36 20.23,8.58L14.92,10L8,3.57L6.09,4.08L10.23,11.25L5.26,12.58L3.29,11.04L1.84,11.43L3.66,14.59L4.43,15.92L6.03,15.5L11.34,14.07L15.69,12.91L21,11.5C21.81,11.26 22.28,10.44 22.07,9.64Z",
  descending: "M2.5,19H21.5V21H2.5V19M9.68,13.27L14.03,14.43L19.34,15.85C20.14,16.06 20.96,15.59 21.18,14.79C21.39,14 20.92,13.17 20.12,12.95L14.81,11.53L12.05,2.5L10.12,2V10.28L5.15,8.95L4.22,6.63L2.77,6.24V11.41L4.37,11.84L9.68,13.27Z",
  level: "M20.56 3.91C21.15 4.5 21.15 5.45 20.56 6.03L16.67 9.92L18.79 19.11L17.38 20.53L13.5 13.1L9.6 17L9.96 19.47L8.89 20.53L7.13 17.35L3.94 15.58L5 14.5L7.5 14.87L11.37 11L3.94 7.09L5.36 5.68L14.55 7.8L18.44 3.91C19 3.33 20 3.33 20.56 3.91Z",
};

/** The small icon before an aircraft's name: taking off, landing or flying level. */
export function phaseIcon(a, text) {
  const phase = flightPhase(a);
  if (!phase) return "";
  return `<svg class="phase ${phase}" viewBox="0 0 24 24" role="img" aria-label="${esc(text[phase])}"><title>${esc(text[phase])}</title><path d="${PHASE_ICONS[phase]}"/></svg>`;
}

const FLAGS_URL = "/fi_airspace/flags";

/** A country's name in the card's language. */
export function countryName(l, code) {
  try {
    return new Intl.DisplayNames([l], { type: "region" }).of(code) || code;
  } catch (_e) {
    return code;
  }
}

/** A small flag, or nothing when the country is not known. */
export function flag(l, code) {
  if (!/^[A-Z]{2}$/.test(code || "")) return "";
  const name = esc(countryName(l, code));
  return `<img class="flag" src="${FLAGS_URL}/${code}.svg" alt="${name}" title="${name}">`;
}

/** Points along the great circle from a to b ([lat, lon]), so that a long route curves as it does on a globe. */
export function greatCircle(a, b, n = 48) {
  const rad = Math.PI / 180;
  const [la1, lo1, la2, lo2] = [a[0] * rad, a[1] * rad, b[0] * rad, b[1] * rad];
  const d = 2 * Math.asin(Math.sqrt(Math.sin((la2 - la1) / 2) ** 2 + Math.cos(la1) * Math.cos(la2) * Math.sin((lo2 - lo1) / 2) ** 2));
  if (!d) return [a, b];
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const f = i / n;
    const A = Math.sin((1 - f) * d) / Math.sin(d);
    const B = Math.sin(f * d) / Math.sin(d);
    const x = A * Math.cos(la1) * Math.cos(lo1) + B * Math.cos(la2) * Math.cos(lo2);
    const y = A * Math.cos(la1) * Math.sin(lo1) + B * Math.cos(la2) * Math.sin(lo2);
    const z = A * Math.sin(la1) + B * Math.sin(la2);
    pts.push([Math.atan2(z, Math.hypot(x, y)) / rad, Math.atan2(y, x) / rad]);
  }
  return pts;
}

function kmBetween(a, b) {
  const rad = Math.PI / 180;
  const h = Math.sin(((b[0] - a[0]) * rad) / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(((b[1] - a[1]) * rad) / 2) ** 2;
  return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
}

/** The leg of a route the aircraft is flying now: the airport pair it is closest to being between. */
export function currentLeg(a) {
  const ports = (a.route?.airports || []).filter((p) => Number.isFinite(p.lat) && Number.isFinite(p.lon));
  if (ports.length < 2) return null;
  const here = [a.lat, a.lon];
  let best = null;
  for (let i = 0; i < ports.length - 1; i++) {
    const from = [ports[i].lat, ports[i].lon];
    const to = [ports[i + 1].lat, ports[i + 1].lon];
    const detour = kmBetween(from, here) + kmBetween(here, to) - kmBetween(from, to);
    if (!best || detour < best.detour) best = { detour, from: ports[i], to: ports[i + 1] };
  }
  return best;
}

// A quadcopter from above: four rotors, the arms and the body.
const ICON_DRONE =
  "M-5 -7.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0 -5zM5 -7.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0 -5zM-5 2.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0 -5zM5 2.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0 -5zM-4.4 -5.4L5.4 4.4L4.4 5.4L-5.4 -4.4zM4.4 -5.4L5.4 -4.4L-4.4 5.4L-5.4 4.4zM-2 -2h4v4h-4z";

const ICON_BIRD =
  "M23 11.5L19.95 10.37C19.69 9.22 19.04 8.56 19.04 8.56C17.4 6.92 14.75 6.92 13.11 8.56L11.63 10.04L5 3C4 7 5 11 7.45 14.22L2 19.5C2 19.5 10.89 21.5 16.07 17.45C18.83 15.29 19.45 14.03 19.84 12.7L23 11.5Z";

/** Whole days from an observation date (YYYY-MM-DD) to today in the given time zone. */
export function daysAgo(date, now = new Date(), timeZone = undefined) {
  const today = new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
  const a = Date.UTC(...today.split("-").map((v, i) => Number(v) - (i === 1 ? 1 : 0)));
  const b = Date.UTC(...String(date).slice(0, 10).split("-").map((v, i) => Number(v) - (i === 1 ? 1 : 0)));
  return Number.isFinite(b) ? Math.max(0, Math.round((a - b) / 86400000)) : null;
}

/** Green today, fading towards grey-green for older observations. */
// Which list section a map selection belongs to.
export function sectionOf(id) {
  const s = String(id || "");
  return s.startsWith("ac:") ? "aircraft" : s.startsWith("bird:") ? "birds" : s.startsWith("fl:") ? "flights" : "zones";
}

export function birdColor(days) {
  const d = Math.min(7, Math.max(0, days ?? 7));
  return `hsl(${145 - d * 6}, ${80 - d * 7}%, ${34 + d * 3}%)`;
}

const OTHER_KINDS = new Set(["glider", "balloon", "ultralight", "drone", "other"]);

/**
 * The aircraft the card is set to show: by kind and highest altitude, with each trail cut to
 * the chosen length. Points come every 15 s from adsb.fi and every 5 s from an own receiver.
 */
export function filterAircraft(list, config, source) {
  const maxAlt = Number(config.aircraft_max_altitude) || null;
  const step = source === "receiver" ? 5 : 15;
  const minutes = Math.max(0, Math.min(15, Number(config.trail_minutes ?? 15)));
  const points = Math.round((minutes * 60) / step);
  return list
    .filter((a) => {
      if (a.kind === "helicopter") return config.show_helicopters !== false;
      if (a.kind === "plane") return config.show_planes !== false;
      if (OTHER_KINDS.has(a.kind)) return config.show_other_aircraft !== false;
      return true;
    })
    .filter((a) => !maxAlt || (a.altitude_m != null && a.altitude_m <= maxAlt))
    .map((a) => (a.trail && a.trail.length > points ? { ...a, trail: points ? a.trail.slice(-points) : [] } : a));
}

/** "HEL – BKK – MEL" with IATA codes where known. */
export function routeText(a) {
  const ports = a.route?.airports || [];
  return ports.length ? ports.map((p) => p.iata || p.code).join(" – ") : "";
}

// --- OpenStreetMap map (same approach as the Baltic Marine map card) ---------
// No libraries: tiles are plain images in Web Mercator, the radius an SVG
// layer and the pins HTML on top.

const TILE = 256;
const TILE_RETRIES = 3;
const MIN_ZOOM = 5;
const MAX_ZOOM = 17;
const PIN_SIZE = 30;
export const OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const OSM_ATTRIBUTION =
  '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>';

const worldSize = (z) => TILE * 2 ** z;

/** Latitude/longitude -> world pixels at zoom z. */
export function project(lat, lon, z) {
  const size = worldSize(z);
  const phi = (Math.max(-85, Math.min(85, lat)) * Math.PI) / 180;
  return {
    x: ((lon + 180) / 360) * size,
    y: ((1 - Math.log(Math.tan(phi) + 1 / Math.cos(phi)) / Math.PI) / 2) * size,
  };
}

/** World pixels at zoom z -> latitude/longitude. */
export function unproject(x, y, z) {
  const size = worldSize(z);
  const n = Math.PI - (2 * Math.PI * y) / size;
  return { lat: (180 / Math.PI) * Math.atan(Math.sinh(n)), lon: (x / size) * 360 - 180 };
}

const pxPerMetre = (lat, z) => worldSize(z) / (40075016.686 * Math.cos((lat * Math.PI) / 180));

/** Largest whole zoom at which a circle of radiusKm fits in w x h pixels. */
export function fitZoom(lat, radiusKm, w, h) {
  const metresPerPx = (2 * radiusKm * 1000 * 1.1) / Math.max(64, Math.min(w, h));
  const z = Math.log2((40075016.686 * Math.cos((lat * Math.PI) / 180)) / (TILE * metresPerPx));
  return Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, Math.floor(z)));
}

/** Tile address of a template: {z}/{x}/{y} and the optional {s} subdomain. */
export function tileUrl(template, z, x, y) {
  return template
    .replace("{z}", z)
    .replace("{x}", x)
    .replace("{y}", y)
    .replace("{s}", "abc"[(x + y) % 3]);
}

const MAP_STYLE = `
  .map { position: relative; margin: 12px 0 0; border-radius: 12px; overflow: hidden; touch-action: pan-y;
         user-select: none; cursor: grab; background: #e8e4dc; outline: none; }
  /* One finger moves the map: the browser must not scroll the page from anything on it. */
  .map.one-finger, .map.one-finger * { touch-action: none; }
  .map.dark { background: #262b30; }
  .map[hidden] { display: none; }
  .map:active { cursor: grabbing; }
  .map .tiles, .map .pins, .map .planes, .map > svg { position: absolute; inset: 0; }
  .map .tiles img { position: absolute; top: 0; left: 0; width: ${TILE}px; height: ${TILE}px; pointer-events: none; }
  .map .tiles img.missing { visibility: hidden; }
  .map.dark:not(.own-tiles) .tiles img { filter: invert(1) hue-rotate(180deg) brightness(0.9) contrast(0.9); }
  .map > svg { width: 100%; height: 100%; pointer-events: none; overflow: visible; }
  .map .trail { fill: none; stroke-width: 2.5; stroke-linecap: round; stroke-linejoin: round; opacity: .85; }
  .map .leg { fill: none; stroke: #37474f; stroke-width: 2; stroke-dasharray: 7 6; opacity: .8; }
  .map.dark .leg { stroke: #cfd8dc; }
  .map .leg.flown { stroke-dasharray: 2 5; opacity: .55; }
  .map .port { fill: var(--card-background-color, #fff); stroke: #37474f; stroke-width: 2; }
  .map .portname { font-size: 11px; font-weight: 700; fill: #263238; paint-order: stroke; stroke: rgba(255,255,255,.9); stroke-width: 3px; }
  .map.dark .portname { fill: #eceff1; stroke: rgba(0,0,0,.75); }
  .map .planes, .map .birds { pointer-events: none; }
  .map .bird { position: absolute; top: 0; left: 0; width: 0; height: 0; pointer-events: auto; cursor: pointer; }
  .map .bird svg { position: absolute; width: 18px; height: 18px; left: -9px; top: -9px; padding: 2px; box-sizing: border-box;
                   border-radius: 50%; background: var(--b); fill: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.45); }
  .map .bird.dim svg { opacity: .35; }
  .map .bird.selected svg { width: 26px; height: 26px; left: -13px; top: -13px; padding: 3px;
                            outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 1px; }
  .map .ac { position: absolute; top: 0; left: 0; width: 0; height: 0; pointer-events: auto; cursor: pointer; }
  .map .ac svg { position: absolute; width: 26px; height: 26px; left: -13px; top: -13px; overflow: visible;
                 filter: drop-shadow(0 1px 1.5px rgba(0,0,0,.55)); }
  .map .ac .body { stroke: #fff; stroke-width: 1.1; stroke-linejoin: round; }
  .map .ac .rotor { stroke: #37474f; stroke-width: 1.4; stroke-linecap: round; opacity: .55; }
  .map .ac .disc { fill: rgba(255,255,255,.35); stroke: #37474f; stroke-width: .6; stroke-dasharray: 1.5 1.5; opacity: .7; }
  .map .ac.ground svg { width: 18px; height: 18px; left: -9px; top: -9px; opacity: .8; }
  .map .ac.selected svg { width: 34px; height: 34px; left: -17px; top: -17px; }
  .map .ac.selected::before { content: ""; position: absolute; left: -22px; top: -22px; width: 40px; height: 40px; border-radius: 50%;
                              border: 2px solid var(--primary-color, #03a9f4); background: color-mix(in srgb, var(--primary-color, #03a9f4) 15%, transparent); }
  .map .ac .lbl { position: absolute; left: 14px; top: 4px; white-space: nowrap; font-size: 10.5px; font-weight: 600; line-height: 1.15;
                  padding: 1px 4px; border-radius: 4px; background: rgba(255,255,255,.85); color: #222; pointer-events: none; }
  .map .ac .lbl .phase { position: static; width: 12px; height: 12px; margin-right: 3px; vertical-align: -2px; fill: currentColor; filter: none; }
  .map.dark .ac .lbl { background: rgba(0,0,0,.65); color: #eee; }
  .map .radius { fill: color-mix(in srgb, var(--primary-color, #03a9f4) 6%, transparent);
                 stroke: var(--primary-color, #03a9f4); stroke-width: 1.5; stroke-dasharray: 6 5; }
  .map .pins { pointer-events: none; }
  .map .home, .map .pin { position: absolute; top: 0; left: 0; width: 0; height: 0; }
  .map .home span { position: absolute; left: -13px; top: -13px; width: 26px; height: 26px; border-radius: 50%;
                    display: flex; align-items: center; justify-content: center; color: #fff;
                    background: var(--primary-color, #03a9f4); border: 2px solid #fff; box-sizing: border-box;
                    box-shadow: 0 1px 3px rgba(0,0,0,.4); }
  .map .home ha-icon { --mdc-icon-size: 16px; }
  .map .pin { pointer-events: auto; cursor: pointer; }
  .map .pin img { position: absolute; width: ${PIN_SIZE}px; height: ${PIN_SIZE}px; left: -${PIN_SIZE / 2}px;
                  top: -${PIN_SIZE / 2}px; filter: drop-shadow(0 1px 2px rgba(0,0,0,.45)); }
  .map .pin.latest img { width: ${PIN_SIZE + 8}px; height: ${PIN_SIZE + 8}px; left: -${PIN_SIZE / 2 + 4}px;
                         top: -${PIN_SIZE / 2 + 4}px; }
  .map .pin.selected img { outline: 3px solid var(--primary-color, #03a9f4); border-radius: 50%; }
  .map .controls { position: absolute; z-index: 2; top: 8px; right: 8px; display: flex; flex-direction: column; gap: 4px; }
  .map button { font: inherit; border: none; border-radius: 8px; cursor: pointer; background: var(--card-background-color, #fff);
                color: var(--primary-text-color); box-shadow: 0 1px 4px rgba(0,0,0,.25); }
  .map .controls button { width: 32px; height: 32px; font-size: 20px; line-height: 1; padding: 0;
                          display: flex; align-items: center; justify-content: center; }
  .map .controls ha-icon { --mdc-icon-size: 18px; }
  .map .info { position: absolute; z-index: 3; left: 8px; bottom: calc(24px + env(safe-area-inset-bottom, 0px)); max-width: min(320px, calc(100% - 16px));
               box-sizing: border-box; padding: 10px 12px; border-radius: 12px; background: var(--card-background-color, #fff);
               color: var(--primary-text-color); box-shadow: 0 4px 16px rgba(0,0,0,.3); cursor: default; font-size: 0.88em; }
  .map .info .name { font-weight: 600; }
  .map.full { position: fixed; inset: 0; z-index: 2147483000; margin: 0; border-radius: 0; }
  .map.full .controls { top: calc(8px + env(safe-area-inset-top, 0px)); right: calc(8px + env(safe-area-inset-right, 0px)); }
  .map.full .legend { top: calc(8px + env(safe-area-inset-top, 0px)); left: calc(8px + env(safe-area-inset-left, 0px)); }
  .map.full .attr { padding-bottom: calc(1px + env(safe-area-inset-bottom, 0px)); }
  .map .attr { position: absolute; z-index: 2; right: 0; bottom: 0; padding: 1px 6px; font-size: 10px;
               background: rgba(255,255,255,.75); color: #333; border-top-left-radius: 6px; }
  .map .attr a { color: inherit; }
  .map.dark .attr { background: rgba(0,0,0,.55); color: #ddd; }
  .map [hidden] { display: none !important; }
`;

/** The map inside the airspace card: tiles, the radius, the zones as SVG polygons and the home. */
class AirspaceMap {
  constructor(el, card, full = false) {
    this.el = el;
    this.card = card;
    this.full = full;
    el.classList.toggle("full", full);
    this.setOneFinger(true);
    this.tiles = new Map(); // "z/x/y" -> <img>
    this.view = null; // {lat, lon, z}; null = fit the area
    this.selected = null; // zone id
    el.tabIndex = 0;
    el.innerHTML = `<div class="tiles"></div><svg class="zones"></svg><svg class="air"></svg><div class="pins"></div><div class="birds"></div><div class="planes"></div><div class="legend"></div><div class="info" hidden></div>
      <div class="controls">
        <button class="zin" type="button">+</button>
        <button class="zout" type="button">−</button>
        <button class="fit" type="button"><ha-icon icon="mdi:crosshairs-gps"></ha-icon></button>
        <button class="full-btn" type="button"><ha-icon icon="${full ? "mdi:close" : "mdi:fullscreen"}"></ha-icon></button>
      </div>
      <div class="attr"><span class="flattr"></span><span class="birdattr"></span><span class="acattr"></span>${OSM_ATTRIBUTION}</div>`;
    el.querySelector(".zin").addEventListener("click", () => this.zoomBy(1));
    el.querySelector(".zout").addEventListener("click", () => this.zoomBy(-1));
    el.querySelector(".fit").addEventListener("click", () => {
      this.view = null;
      this.draw();
    });
    el.querySelector(".full-btn").addEventListener("click", () => (full ? card._closeFullMap() : card._openFullMap()));
    el.addEventListener(
      "wheel",
      (ev) => {
        // Plain scrolling scrolls the dashboard; Ctrl/⌘ + wheel zooms the map.
        if (!ev.ctrlKey && !ev.metaKey) return;
        ev.preventDefault();
        const r = el.getBoundingClientRect();
        this.zoomBy(ev.deltaY < 0 ? 1 : -1, ev.clientX - r.left, ev.clientY - r.top);
      },
      { passive: false },
    );
    el.addEventListener("keydown", (ev) => {
      const step = { ArrowLeft: [-64, 0], ArrowRight: [64, 0], ArrowUp: [0, -64], ArrowDown: [0, 64] }[ev.key];
      if (step) {
        ev.preventDefault();
        this.panBy(step[0], step[1]);
      } else if (ev.key === "+" || ev.key === "=") this.zoomBy(1);
      else if (ev.key === "-") this.zoomBy(-1);
      else if (ev.key === "Escape") {
        if (full && !this.selected) card._closeFullMap();
        else card._select(null);
      }
    });
    this.setupDrag();
    this.resize = new ResizeObserver(() => this.draw());
    this.resize.observe(el);
  }

  /** Touch in the card: one finger moves the map, or scrolls the page and two fingers move the map. */
  setOneFinger(on) {
    this.oneFinger = on || this.full; // in full screen there is nothing to scroll
    this.el.classList.toggle("one-finger", this.oneFinger);
  }

  setupDrag() {
    const el = this.el;
    const pointers = new Map();
    let moved = false;
    let pinch = null;
    let downTarget = null;
    let lastTap = null;
    el.addEventListener("pointerdown", (ev) => {
      if (ev.target.closest(".controls, .info, .attr")) return;
      pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
      moved = false;
      downTarget = ev.composedPath()[0];
      // With two-finger moving, one finger is left to the browser to scroll the page (touch-action: pan-y).
      if (ev.pointerType !== "touch" || this.oneFinger) el.setPointerCapture(ev.pointerId);
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2 };
        for (const id of pointers.keys()) {
          try {
            el.setPointerCapture(id);
          } catch (_e) {
            // The first finger may have been taken by page scrolling already.
          }
        }
      }
    });
    el.addEventListener("pointermove", (ev) => {
      const prev = pointers.get(ev.pointerId);
      if (!prev) return;
      const cur = { x: ev.clientX, y: ev.clientY };
      pointers.set(ev.pointerId, cur);
      if (ev.pointerType === "touch" && !this.oneFinger && pointers.size < 2) return;
      if (pointers.size === 2 && pinch) {
        const [a, b] = [...pointers.values()];
        const d = Math.hypot(a.x - b.x, a.y - b.y);
        const mx = (a.x + b.x) / 2;
        const my = (a.y + b.y) / 2;
        // Both fingers moving together drag the map; spreading or pinching zooms.
        if (mx !== pinch.mx || my !== pinch.my) this.panBy(pinch.mx - mx, pinch.my - my);
        pinch.mx = mx;
        pinch.my = my;
        if (Math.abs(Math.log2(d / pinch.d)) >= 0.6) {
          const r = el.getBoundingClientRect();
          this.zoomBy(d > pinch.d ? 1 : -1, mx - r.left, my - r.top);
          pinch.d = d;
        }
        moved = true;
        return;
      }
      const dx = cur.x - prev.x;
      const dy = cur.y - prev.y;
      // A fingertip shakes more than a mouse: a tap must not turn into a drag.
      if (!moved && Math.hypot(dx, dy) < (ev.pointerType === "touch" ? 8 : 3)) {
        pointers.set(ev.pointerId, prev);
        return;
      }
      moved = true;
      this.panBy(-dx, -dy);
    });
    const end = (ev) => {
      if (!pointers.has(ev.pointerId)) return;
      pointers.delete(ev.pointerId);
      if (pointers.size < 2) pinch = null;
      if (!moved && ev.type === "pointerup") {
        const ac = downTarget?.closest?.("[data-ac]");
        const bird = downTarget?.closest?.("[data-bird]");
        const flight = downTarget?.closest?.("[data-flight]");
        const zone = downTarget?.closest?.("[data-zone]");
        this.card._select(ac ? `ac:${ac.dataset.ac}` : bird ? `bird:${bird.dataset.bird}` : flight ? `fl:${flight.dataset.flight}` : zone ? zone.dataset.zone : null);
        // Double-click or double-tap zooms in. Counted here because the browser sends no
        // dblclick when the first click redraws the area or aircraft under the pointer.
        const tap = { x: ev.clientX, y: ev.clientY, at: ev.timeStamp };
        if (lastTap && tap.at - lastTap.at < 400 && Math.hypot(tap.x - lastTap.x, tap.y - lastTap.y) < 24) {
          const r = el.getBoundingClientRect();
          this.zoomBy(1, tap.x - r.left, tap.y - r.top);
          lastTap = null;
        } else lastTap = tap;
      } else lastTap = null;
    };
    el.addEventListener("pointerup", end);
    el.addEventListener("pointercancel", end);
  }

  update(data, options) {
    const changed = data.key !== this.data?.key;
    const planesMoved = data.airKey !== this.data?.airKey;
    const birdsChanged = data.birdKey !== this.data?.birdKey;
    this.data = data;
    this.options = options;
    if (changed || options.key !== this.optionsKey) {
      this.optionsKey = options.key;
      this.draw();
    } else if (planesMoved) {
      // Aircraft move every few seconds: redraw only them, not the tiles and zones.
      this.drawAircraft();
      this.drawLegend();
      this.drawInfo();
    }
    if (birdsChanged && !changed && options.key === this.optionsKey) this.drawBirds();
  }

  destroy() {
    this.resize.disconnect();
  }

  currentView() {
    if (this.view) return this.view;
    const d = this.data;
    const w = this.el.clientWidth || 400;
    const h = this.el.clientHeight || 225;
    const z = Number(this.options.zoom) || fitZoom(d.lat, d.radius || 15, w, h);
    return { lat: d.lat, lon: d.lon, z: Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, z)) };
  }

  panBy(dx, dy) {
    if (!this.data) return;
    const v = this.currentView();
    const c = project(v.lat, v.lon, v.z);
    const p = unproject(c.x + dx, c.y + dy, v.z);
    this.view = { lat: p.lat, lon: p.lon, z: v.z };
    this.draw();
  }

  /** Zoom one step, keeping the point under (px, py) in place. */
  zoomBy(step, px, py) {
    if (!this.data) return;
    const v = this.currentView();
    const z = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, v.z + step));
    if (z === v.z) return;
    const ox = px === undefined ? 0 : px - this.el.clientWidth / 2;
    const oy = py === undefined ? 0 : py - this.el.clientHeight / 2;
    const c = project(v.lat, v.lon, v.z);
    const anchor = unproject(c.x + ox, c.y + oy, v.z);
    const a = project(anchor.lat, anchor.lon, z);
    const p = unproject(a.x - ox, a.y - oy, z);
    this.view = { lat: p.lat, lon: p.lon, z };
    this.draw();
  }

  select(id) {
    this.selected = id;
    this.drawZones();
    this.drawBirds();
    this.drawAircraft();
    this.drawInfo();
  }

  /** Full screen covers the list, so what was tapped is described on the map itself. */
  drawInfo() {
    if (!this.full) return;
    const info = this.el.querySelector(".info");
    const html = this.selected ? this.card._infoHtml(this.selected) : "";
    info.hidden = !html;
    info.innerHTML = html;
  }

  draw() {
    const d = this.data;
    if (!d || !Number.isFinite(d.lat) || !Number.isFinite(d.lon)) return;
    const w = this.el.clientWidth;
    const h = this.el.clientHeight;
    if (!w || !h) return;
    const view = this.currentView();
    const c = project(view.lat, view.lon, view.z);
    this.toScreen = (lat, lon) => {
      const p = project(lat, lon, view.z);
      return { x: p.x - c.x + w / 2, y: p.y - c.y + h / 2 };
    };
    this.drawTiles(view, c, w, h);
    this.drawZones();
    this.drawBirds();
    this.drawAircraft();
    this.drawLegend();
    this.drawInfo();
    this.el.classList.toggle("dark", this.options.dark);
    this.el.classList.toggle("own-tiles", Boolean(this.options.tile_url));
    const tr = this.options.text;
    this.el.querySelector(".zin").title = tr.zoom_in;
    this.el.querySelector(".zout").title = tr.zoom_out;
    this.el.querySelector(".fit").title = tr.recenter;
    this.el.querySelector(".full-btn").title = this.full ? tr.close : tr.fullscreen;
  }

  drawTiles(view, c, w, h) {
    const layer = this.el.querySelector(".tiles");
    const z = view.z;
    const n = 2 ** z;
    const template = this.options.tile_url || OSM_TILES;
    const x0 = Math.floor((c.x - w / 2) / TILE);
    const x1 = Math.floor((c.x + w / 2) / TILE);
    const y0 = Math.max(0, Math.floor((c.y - h / 2) / TILE));
    const y1 = Math.min(n - 1, Math.floor((c.y + h / 2) / TILE));
    const want = new Set();
    for (let tx = x0; tx <= x1; tx++) {
      for (let ty = y0; ty <= y1; ty++) {
        const key = `${template}|${z}/${tx}/${ty}`;
        want.add(key);
        let img = this.tiles.get(key);
        if (!img) {
          img = document.createElement("img");
          img.alt = "";
          img.draggable = false;
          img.decoding = "async";
          // Home Assistant sends no Referer to other sites, but the OpenStreetMap
          // tile usage policy requires one: send the origin only.
          img.referrerPolicy = "strict-origin-when-cross-origin";
          let tries = 0;
          img.addEventListener("load", () => img.classList.remove("missing"));
          img.addEventListener("error", () => {
            img.classList.add("missing");
            // A few more tries, further apart each time, while the tile is still on the map.
            if (++tries > TILE_RETRIES) return;
            setTimeout(() => {
              if (img.isConnected && this.tiles.get(key) === img) img.src = img.src;
            }, 5000 * tries);
          });
          img.src = tileUrl(template, z, ((tx % n) + n) % n, ty);
          this.tiles.set(key, img);
          layer.appendChild(img);
        }
        img.style.transform = `translate(${Math.round(tx * TILE - c.x + w / 2)}px, ${Math.round(ty * TILE - c.y + h / 2)}px)`;
      }
    }
    for (const [key, img] of this.tiles) {
      if (!want.has(key)) {
        img.remove();
        this.tiles.delete(key);
      }
    }
  }

  drawZones() {
    const d = this.data;
    if (!d || !this.toScreen) return;
    const view = this.currentView();
    const o = this.toScreen(d.lat, d.lon);
    const path = (ring) =>
      ring
        .map(([lon, lat], i) => {
          const p = this.toScreen(lat, lon);
          return `${i ? "L" : "M"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`;
        })
        .join("") + "Z";
    // Inactive first, then active, the selected one last so that it is drawn on top.
    const order = [...d.features].sort(
      (a, b) =>
        (a.id === this.selected) - (b.id === this.selected) ||
        a.properties.active - b.properties.active ||
        SEVERITY[a.properties.restriction] - SEVERITY[b.properties.restriction],
    );
    const shapes = (this.options.zones === false ? [] : order)
      .map((f) => {
        const rings = f.geometry.type === "Polygon" ? f.geometry.coordinates : f.geometry.coordinates.map((p) => p[0]);
        const cls = `zone ${f.properties.active ? "on" : "soon"}${f.id === this.selected ? " selected" : ""}`;
        const style = `--c:${zoneColor(f.properties)}`;
        const title = `<title>${esc(f.properties.name)}</title>`;
        // An area a few pixels across at this zoom is drawn as a ring big enough to see and tap.
        const pts = rings.flat().map(([lon, lat]) => this.toScreen(lat, lon));
        const xs = pts.map((p) => p.x);
        const ys = pts.map((p) => p.y);
        if (Math.max(...xs) - Math.min(...xs) < 40 && Math.max(...ys) - Math.min(...ys) < 40) {
          const cx = (Math.max(...xs) + Math.min(...xs)) / 2;
          const cy = (Math.max(...ys) + Math.min(...ys)) / 2;
          return `<circle class="${cls} tiny" data-zone="${esc(f.id)}" cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="22" style="${style}">${title}</circle>`;
        }
        return `<path class="${cls}" data-zone="${esc(f.id)}" d="${rings.map(path).join("")}" style="${style}">${title}</path>`;
      })
      .join("");
    const radius = d.radius
      ? `<circle class="radius" cx="${o.x}" cy="${o.y}" r="${d.radius * 1000 * pxPerMetre(d.lat, view.z)}"/>`
      : "";
    this.el.querySelector("svg.zones").innerHTML = radius + shapes + this.flightShapes(view);
    this.el.querySelector(".flattr").innerHTML = this.options.flights && d.hasFlights ? this.options.flightAttribution : "";
    this.el.querySelector(".pins").innerHTML = `<div class="home" style="transform: translate(${o.x.toFixed(1)}px, ${o.y.toFixed(1)}px)"><span><ha-icon icon="mdi:home"></ha-icon></span></div>`;
  }

  /** Announced drone flights, on top of the zones: the area and a drone in the middle of it. */
  flightShapes(view) {
    if (!this.options.flights) return "";
    const id = (f) => `fl:${f.id}`;
    return [...this.data.flights]
      .sort((a, b) => (id(a) === this.selected) - (id(b) === this.selected) || a.active - b.active)
      .map((f) => {
        const c = this.toScreen(f.lat, f.lon);
        const cls = `zone flight ${f.active ? "on" : "soon"}${id(f) === this.selected ? " selected" : ""}`;
        const pts = (f.polygon || []).map(([lon, lat]) => this.toScreen(lat, lon));
        const shape = pts.length
          ? `<path class="${cls}" d="${pts.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join("")}Z"/>`
          : `<circle class="${cls}" cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${((f.radius_m || 0) * pxPerMetre(f.lat, view.z)).toFixed(1)}"/>`;
        const title = [this.options.text.kind_flight, f.reasonText, f.when].filter(Boolean).join(" · ");
        return `<g data-flight="${esc(f.id)}" style="--c:${FLIGHT_COLOR}"><title>${esc(title)}</title>${shape}
          <g class="drone" transform="translate(${c.x.toFixed(1)} ${c.y.toFixed(1)})"><circle r="12"/><path d="${ICON_DRONE}"/></g></g>`;
      })
      .join("");
  }

  drawLegend() {
    const d = this.data;
    if (!d) return;
    const tr = this.options.text;
    const kinds = this.options.zones === false ? [] : [...new Set(d.features.map((f) => colorKey(f.properties)))];
    const planes = this.options.aircraft && d.aircraft.length > 0;
    const legend = this.el.querySelector(".legend");
    const flights = this.options.flights && d.flights.length > 0;
    legend.hidden = !this.options.legend || (!kinds.length && !planes && !flights);
    const scale = planes
      ? `<span class="alt">${esc(tr.alt_scale)} 0<b style="background:${ALT_GRADIENT}"></b>${esc(this.options.altMax)}</span>`
      : "";
    legend.innerHTML = kinds
      .map((k) => `<span><i style="background:${COLORS[k]}"></i>${esc(tr[`kind_${k}`])}</span>`)
      .join("") + (flights ? `<span><i style="background:${FLIGHT_COLOR}"></i>${esc(tr.kind_flight)}</span>` : "") + scale;
  }

  /** Bird observations: a small marker each, the selected species larger and on top. */
  drawBirds() {
    const d = this.data;
    if (!d || !this.toScreen) return;
    const layer = this.el.querySelector(".birds");
    const show = this.options.birds && d.birds.length > 0;
    this.el.querySelector(".birdattr").innerHTML = this.options.birds && d.hasBirds ? this.options.birdAttribution : "";
    if (!show) {
      layer.innerHTML = "";
      return;
    }
    const taxon = String(this.selected || "").startsWith("bird:") ? this.selected.slice(5) : null;
    const order = [...d.birds].sort((a, b) => (a.taxon === taxon) - (b.taxon === taxon) || (b.days ?? 99) - (a.days ?? 99));
    layer.innerHTML = order
      .map((o) => {
        const p = this.toScreen(o.lat, o.lon);
        const cls = `bird${o.taxon === taxon ? " selected" : taxon ? " dim" : ""}`;
        const title = [o.species, o.count ? `${o.count}` : "", o.when].filter(Boolean).join(" · ");
        return `<div class="${cls}" data-bird="${esc(o.taxon)}" title="${esc(title)}" style="transform: translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px); --b:${birdColor(o.days)}"><svg viewBox="0 0 24 24"><path d="${ICON_BIRD}"/></svg></div>`;
      })
      .join("");
  }

  /** Aircraft: trails coloured by height, the selected one's route and the markers on top. */
  drawAircraft() {
    const d = this.data;
    if (!d || !this.toScreen) return;
    const svg = this.el.querySelector("svg.air");
    const layer = this.el.querySelector(".planes");
    const acattr = this.el.querySelector(".acattr");
    const show = this.options.aircraft && d.aircraft.length > 0;
    acattr.innerHTML = this.options.aircraft && d.aircraftSource ? this.options.acAttribution : "";
    if (!show) {
      svg.innerHTML = "";
      layer.innerHTML = "";
      return;
    }
    const tr = this.options.text;
    const xy = (lat, lon) => {
      const p = this.toScreen(lat, lon);
      return `${p.x.toFixed(1)} ${p.y.toFixed(1)}`;
    };
    const selectedHex = String(this.selected || "").startsWith("ac:") ? this.selected.slice(3) : null;
    let lines = "";
    if (this.options.trails) {
      for (const a of d.aircraft) {
        const pts = [...(a.trail || []), [a.lat, a.lon, a.altitude_m]];
        if (pts.length < 2) continue;
        // One path per run of the same colour, so a long trail is a few elements, not sixty.
        let run = null;
        for (let i = 1; i < pts.length; i++) {
          const color = altColor(pts[i][2], a.on_ground && i === pts.length - 1);
          if (!run || run.color !== color) {
            if (run) lines += `<path class="trail" stroke="${run.color}" d="${run.d}"/>`;
            run = { color, d: `M${xy(pts[i - 1][0], pts[i - 1][1])}` };
          }
          run.d += `L${xy(pts[i][0], pts[i][1])}`;
        }
        if (run) lines += `<path class="trail" stroke="${run.color}" d="${run.d}"/>`;
      }
    }
    const sel = selectedHex ? d.aircraft.find((a) => a.hex === selectedHex) : null;
    const leg = sel && this.options.routes !== false ? currentLeg(sel) : null;
    if (leg) {
      const line = (pts) => "M" + pts.map(([la, lo]) => xy(la, lo)).join("L");
      const here = [sel.lat, sel.lon];
      lines += `<path class="leg flown" d="${line(greatCircle([leg.from.lat, leg.from.lon], here))}"/>`;
      lines += `<path class="leg" d="${line(greatCircle(here, [leg.to.lat, leg.to.lon]))}"/>`;
      for (const port of [leg.from, leg.to]) {
        const p = this.toScreen(port.lat, port.lon);
        lines += `<circle class="port" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="5"><title>${esc(port.name || port.code)}</title></circle>
          <text class="portname" x="${(p.x + 8).toFixed(1)}" y="${(p.y + 4).toFixed(1)}">${esc(port.iata || port.code)}</text>`;
      }
    }
    svg.innerHTML = lines;
    const mode = this.options.labels || "auto";
    const labels = mode === "always" || (mode === "auto" && d.aircraft.length <= 12);
    const nf = this.options.formatAlt;
    // Higher aircraft are drawn above lower ones; the selected one last.
    const order = [...d.aircraft].sort(
      (a, b) => (a.hex === selectedHex) - (b.hex === selectedHex) || (a.altitude_m ?? -1) - (b.altitude_m ?? -1),
    );
    layer.innerHTML = order
      .map((a) => {
        const p = this.toScreen(a.lat, a.lon);
        const cls = `ac${a.on_ground ? " ground" : ""}${a.hex === selectedHex ? " selected" : ""}`;
        const kind = tr[`ac_${a.kind}`] || tr.ac_other;
        const alt = a.on_ground ? tr.on_ground : nf(a.altitude_m);
        const phase = flightPhase(a);
        const title = [acLabel(a), a.description || a.type || kind, alt, phase ? tr[phase] : ""].filter(Boolean).join(" · ");
        const lbl = labels || a.hex === selectedHex
          ? `<span class="lbl">${phaseIcon(a, tr)}${esc(acLabel(a))}${alt ? `<br>${esc(alt)}` : ""}</span>`
          : "";
        return `<div class="${cls}" data-ac="${esc(a.hex)}" title="${esc(title)}" style="transform: translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)">${acIcon(a)}${lbl}</div>`;
      })
      .join("");
  }
}

function num(state) {
  const n = Number(state?.state);
  return state && state.state !== "unknown" && state.state !== "unavailable" && !Number.isNaN(n)
    ? n
    : null;
}

// Default locale per home country (Settings > System > General > Country).
const COUNTRY_LOCALES = {
  FI: "fi-FI", AX: "sv-AX", SE: "sv-SE", NO: "nb-NO", DK: "da-DK", IS: "is-IS",
  EE: "et-EE", DE: "de-DE", AT: "de-AT", CH: "de-CH", NL: "nl-NL", BE: "nl-BE",
  FR: "fr-FR", ES: "es-ES", IT: "it-IT", PL: "pl-PL", GB: "en-GB", IE: "en-IE",
  US: "en-US", CA: "en-CA", AU: "en-AU",
};

function supported(locale) {
  try {
    return Intl.DateTimeFormat.supportedLocalesOf([locale]).length > 0;
  } catch (_e) {
    return false;
  }
}

/**
 * Locale used for "Use language setting" formats. Combines the user's
 * language with the Home Assistant home country so that e.g. an English UI
 * in Finland shows 15.12.2026 like Finns expect, not 12/15/2026.
 */
export function regionLocale(hass) {
  const language = hass?.locale?.language || hass?.language || "en";
  const country = String(hass?.config?.country || "").toUpperCase();
  if (!country) return language;
  const base = language.split("-")[0];
  const native = COUNTRY_LOCALES[country];
  // Use the country's own conventions when the language is spoken there
  // or is English (used as a lingua franca), otherwise language-COUNTRY.
  if (native && (base === "en" || native.startsWith(`${base}-`))) return native;
  if (native && base === "sv" && country === "FI") return "sv-FI";
  const combined = `${base}-${country}`;
  return supported(combined) ? combined : language;
}

/** Locale for dates honoring the profile's Date format setting. */
function dateLocale(hass) {
  const f = hass?.locale?.date_format;
  if (f === "system") return undefined;
  return regionLocale(hass);
}

/** Locale for numbers honoring the profile's Number format setting. */
function numberLocale(hass) {
  switch (hass?.locale?.number_format) {
    case "comma_decimal": return "en-US";
    case "decimal_comma": return "de-DE";
    case "space_comma": return "fr-FR";
    case "system": return undefined;
    case "none": return "en-US";
    default: return regionLocale(hass);
  }
}

export function formatNumber(hass, n, digits = 1) {
  if (n == null || Number.isNaN(Number(n))) return "–";
  return Number(n).toLocaleString(numberLocale(hass), {
    maximumFractionDigits: digits,
    useGrouping: hass?.locale?.number_format !== "none",
  });
}

export function pct(hass, n) {
  return n == null ? "–" : `${formatNumber(hass, n)} %`;
}

export function formatDateTime(hass, iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const loc = dateLocale(hass);
  const tf = hass?.locale?.time_format;
  const hour12 = tf === "12" ? true : tf === "24" ? false : undefined;
  const timeZone = hass?.locale?.time_zone === "server" && hass?.config?.time_zone ? hass.config.time_zone : undefined;
  const opts = { timeZone };
  const dateParts = new Intl.DateTimeFormat(loc, { ...opts, day: "numeric", month: "numeric", year: "numeric" }).formatToParts(d);
  const time = new Intl.DateTimeFormat(loc, { ...opts, hour: "2-digit", minute: "2-digit", hour12 }).format(d);
  const order = { DMY: ["day", "month", "year"], MDY: ["month", "day", "year"], YMD: ["year", "month", "day"] }[hass?.locale?.date_format];
  let dateText;
  if (order) {
    const get = (type) => dateParts.find((p) => p.type === type)?.value ?? "";
    const sep = (dateParts.find((p) => p.type === "literal")?.value ?? ".").trim() || " ";
    dateText = order.map(get).join(sep);
  } else {
    dateText = dateParts.map((p) => p.value).join("");
  }
  return `${dateText} ${time}`;
}
const CARD_STYLE = `
  ha-card { padding: 16px; }
  .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .title { font-size: 1.2em; font-weight: 500; }
  .sub { font-size: 0.82em; color: var(--secondary-text-color); }
  .chip { font-size: 0.95em; font-weight: 600; padding: 6px 12px; border-radius: 14px; color: #fff;
          white-space: nowrap; cursor: pointer; display: inline-flex; align-items: center; gap: 4px; }
  .chip ha-icon { --mdc-icon-size: 18px; }
  .chip.caution { color: #222; }
  .reason { margin-top: 6px; }
  .list { margin-top: 12px; border-top: 1px solid var(--divider-color); }
  .row { padding: 10px 4px; border-bottom: 1px solid var(--divider-color); cursor: pointer; }
  .row.selected { border-left: 3px solid var(--c); padding-left: 8px; background: var(--secondary-background-color); }
  .row .top { display: flex; align-items: center; gap: 8px; }
  .dot { width: 10px; height: 10px; border-radius: 50%; flex: none; background: var(--c); }
  .phase { width: 18px; height: 18px; flex: none; fill: var(--secondary-text-color); }
  .phase.level { transform: rotate(45deg); }
  .flag { height: 12px; width: 18px; flex: none; object-fit: cover; border-radius: 2px; box-shadow: 0 0 0 1px rgba(128,128,128,.4); vertical-align: -1px; }
  .route { white-space: nowrap; }
  .sub .flag, .details .flag { width: 15px; height: 10px; margin: 0 4px 0 1px; vertical-align: 0; }
  /* In a narrow card the tags give way, not the callsign. */
  .row[data-ac] .name { flex: 1 0 auto; }
  .row[data-ac] .tag { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .row .name { flex: 1 1 0; min-width: 0; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .row .dist { font-weight: 600; white-space: nowrap; }
  .row .sub { margin-left: 18px; }
  .tag { font-size: 0.7em; font-weight: 700; padding: 1px 6px; border-radius: 6px; background: #ffb300; color: #222; }
  .tag.heli { background: #5c6bc0; color: #fff; }
  .tag.mil { background: #607d8b; color: #fff; }
  .tag.sos { background: #c62828; color: #fff; }
  .section { display: flex; align-items: center; gap: 6px; margin-top: 16px; font-weight: 500; }
  .section ha-icon { --mdc-icon-size: 18px; color: var(--secondary-text-color); }
  .section .count { margin-left: auto; font-weight: 600; }
  .section + .list { margin-top: 6px; }
  .section.toggle { width: 100%; border: 0; background: none; color: inherit; font: inherit; font-weight: 500; text-align: left;
                    padding: 10px 4px; margin-top: 4px; cursor: pointer; border-radius: 8px; }
  .section.toggle:first-child { margin-top: 8px; }
  .section.toggle:hover { background: var(--secondary-background-color); }
  .section.toggle:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .section .chev { width: 20px; height: 20px; flex: none; fill: var(--secondary-text-color); transition: transform .2s; }
  .section.toggle[aria-expanded="true"] .chev { transform: rotate(180deg); }
  .section.toggle + .section.toggle { border-top: 1px solid var(--divider-color); border-radius: 0; }
  .note { margin: 6px 0 0 18px; }
  .details { margin: 8px 0 0 18px; font-size: 0.88em; display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; }
  .details .k { color: var(--secondary-text-color); }
  .msg { margin: 8px 0 0 18px; padding: 8px 10px; border-radius: 8px; font-size: 0.85em; white-space: pre-wrap;
         background: color-mix(in srgb, #ffb300 22%, var(--card-background-color, #fff)); font-family: var(--code-font-family, monospace); }
  .links { margin: 8px 0 0 18px; font-size: 0.85em; }
  .links a { color: var(--primary-color); }
  .empty { color: var(--secondary-text-color); padding: 12px 4px; }
  .footer { margin-top: 10px; font-size: 0.7em; color: var(--secondary-text-color); }
  .map .zone { fill: var(--c); fill-opacity: .28; stroke: var(--c); stroke-width: 2; pointer-events: visiblePainted; cursor: pointer; }
  .map .zone.soon { fill-opacity: .1; stroke-dasharray: 5 4; }
  .map .zone.selected { fill-opacity: .45; stroke-width: 3.5; }
  .map .zone.tiny { stroke-width: 3; }
  .map .drone { pointer-events: visiblePainted; cursor: pointer; }
  .map .drone circle { fill: var(--c); stroke: #fff; stroke-width: 1.5; }
  .map .drone path { fill: #fff; }
  .map .legend { position: absolute; z-index: 2; top: 8px; left: 8px; max-width: 60%; display: flex; flex-wrap: wrap; gap: 4px 10px;
                 padding: 4px 8px; border-radius: 8px; font-size: 11px; background: var(--card-background-color, #fff);
                 color: var(--primary-text-color); box-shadow: 0 1px 4px rgba(0,0,0,.25); pointer-events: none; }
  .map .legend span { display: inline-flex; align-items: center; gap: 4px; }
  .map .legend i { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
  .map .legend .alt b { width: 64px; height: 8px; border-radius: 4px; display: inline-block; }
`;

const STYLE = CARD_STYLE + MAP_STYLE;

function distanceText(hass, l, km) {
  if (km == null) return "";
  if (Number(km) === 0) return t(l, "inside");
  return Number(km) < 1 ? `${formatNumber(hass, Number(km) * 1000, 0)} m` : `${formatNumber(hass, km, 1)} km`;
}

function whenText(l, days) {
  if (days == null) return "";
  if (days === 0) return t(l, "today");
  if (days === 1) return t(l, "yesterday");
  return t(l, "days_ago", { n: days });
}

function validityText(hass, l, z) {
  if (z.active) return z.next_change ? t(l, "until", { t: formatDateTime(hass, z.next_change) }) : t(l, "in_force");
  return t(l, "from", { t: formatDateTime(hass, z.next_change) });
}

function typeText(l, z) {
  return t(l, `type_${z.type}`);
}

function chip(l, status) {
  const color = STATUS_COLORS[status] || "#757575";
  return `<span class="chip ${esc(status)}" style="background:${color}"><ha-icon icon="${STATUS_ICONS[status] || "mdi:help"}"></ha-icon>${esc(t(l, status))}</span>`;
}

const imperial = (hass) => hass?.config?.unit_system?.length === "mi";

/** Altitude in the user's units: metres (feet) or feet (metres) with an imperial unit system. */
export function altitudeText(hass, m, both = false) {
  if (m == null || !Number.isFinite(Number(m))) return "";
  const ft = Number(m) / 0.3048;
  const metres = `${formatNumber(hass, Math.round(Number(m) / 10) * 10, 0)} m`;
  const feet = `${formatNumber(hass, Math.round(ft / 100) * 100, 0)} ft`;
  const [a, b] = imperial(hass) ? [feet, metres] : [metres, feet];
  return both ? `${a} (${b})` : a;
}

/** When a drone flight is announced for: "31.12.2026 16:00 – 18:00", with the end's date when it is another day. */
export function flightTime(hass, f) {
  const start = formatDateTime(hass, f.start);
  const end = formatDateTime(hass, f.end);
  // The part both share up to the last space is the date.
  const day = (s) => s.slice(0, s.search(/\d{1,2}[:.]\d{2}(?!.*\d[:.]\d{2})/));
  return `${start} – ${day(start) && day(start) === day(end) ? end.slice(day(end).length) : end}`;
}

function flightAltitude(hass, l, f) {
  const a = altitudeText(hass, f.altitude_m);
  return a ? `${t(l, "up_to", { a })} ${t(l, "above_ground")}` : "";
}

/** The usual reasons in the card's language; what the pilot wrote as it is. */
function reasonText(l, reason) {
  const key = String(reason || "").toLowerCase();
  return ["aerial filming", "surveillance"].includes(key) ? t(l, key) : reason || "";
}

/** Speed: km/h (knots), or mph (knots) with an imperial unit system. */
export function speedText(hass, kmh) {
  if (kmh == null || !Number.isFinite(Number(kmh))) return "";
  const kn = `${formatNumber(hass, Number(kmh) / 1.852, 0)} kn`;
  return imperial(hass)
    ? `${formatNumber(hass, Number(kmh) / 1.609344, 0)} mph (${kn})`
    : `${formatNumber(hass, kmh, 0)} km/h (${kn})`;
}

function verticalText(hass, l, ms) {
  if (ms == null || !Number.isFinite(Number(ms))) return "";
  const phase = flightPhase({ vertical_rate_ms: ms });
  if (phase === "level") return t(l, phase);
  const value = imperial(hass)
    ? `${formatNumber(hass, Math.abs(ms) * 196.85, 0)} ft/min`
    : `${formatNumber(hass, Math.abs(ms), 1)} m/s`;
  return `${t(l, phase)} ${value}`;
}

const COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const WIND_UNITS = { "km/h": 3.6, mph: 2.236936, kn: 1.943844, "ft/s": 3.28084 };

const known = (v) => v != null && Number.isFinite(Number(v));

/** Wind in the user's wind speed unit, and the direction it blows from. */
export function windText(hass, ms, bearing) {
  if (!known(ms)) return "";
  const unit = hass?.config?.unit_system?.wind_speed;
  const speed = WIND_UNITS[unit] ? `${formatNumber(hass, Number(ms) * WIND_UNITS[unit], 0)} ${unit}` : `${formatNumber(hass, ms, 0)} m/s`;
  return known(bearing) ? `${speed} · ${COMPASS[Math.round(Number(bearing) / 45) % 8]} (${formatNumber(hass, bearing, 0)}°)` : speed;
}

/** Temperature in the user's unit. */
export function temperatureText(hass, c) {
  if (!known(c)) return "";
  return hass?.config?.unit_system?.temperature === "°F"
    ? `${formatNumber(hass, Number(c) * 1.8 + 32, 0)} °F`
    : `${formatNumber(hass, c, 0)} °C`;
}

function moreInfo(el, entityId) {
  if (!entityId) return;
  el.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
}

class BaseCard extends HTMLElement {
  static getStubConfig(hass) {
    const [device] = findLocations(hass);
    return device ? { device_id: device } : {};
  }

  setConfig(config) {
    this._config = { ...this.constructor.defaults, ...config };
    this._render();
  }

  // Home Assistant sets this at every state change in the house: draw only when something shown here changed.
  set hass(hass) {
    const old = this._hass;
    this._hass = hass;
    if (!old || this._changed(old, hass)) this._render();
  }

  // Back on the page after another view: the map was taken down, so draw it again.
  connectedCallback() {
    this._render();
  }

  _changed(old, hass) {
    return !this._ents
      || ["entities", "locale", "language", "config", "themes"].some((key) => old[key] !== hass[key])
      || Object.values(this._ents).some((id) => old.states?.[id] !== hass.states?.[id]);
  }

  _device() {
    return this._config?.device_id || findLocations(this._hass)[0];
  }
}

class FiAirspaceCard extends BaseCard {
  static defaults = {
    show_map: true, show_list: true, list_count: 20, map_aspect_ratio: "4:3", map_theme: "auto", touch_pan: "one_finger", legend: true,
    show_zones: true, show_aircraft: true, show_planes: true, show_helicopters: true, show_other_aircraft: true,
    show_trails: true, trail_minutes: 15, show_routes: true, aircraft_labels: "auto", show_aircraft_list: true, aircraft_count: 10,
    show_flights: true, flight_count: 10, show_birds: true, bird_count: 10,
    zones_open: false, aircraft_open: false, flights_open: false, birds_open: false,
  };

  static getConfigElement() {
    const el = document.createElement("fi-airspace-card-editor");
    el.kind = "map";
    return el;
  }

  getCardSize() {
    return this._config?.show_map === false ? 4 : 10;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _select(id) {
    this._selected = this._selected === id ? null : id;
    // A tap on the map opens the list section of what was tapped, so its details show.
    if (this._selected) this._setOpen(sectionOf(this._selected), true);
    this._map?.select(this._selected);
    this._fullMap?.select(this._selected);
    this._renderList();
  }

  _isOpen(key) {
    return this._open?.[key] ?? this._config[`${key}_open`] === true;
  }

  _setOpen(key, open) {
    this._open = { ...this._open, [key]: open };
  }

  // A list section with a heading that opens and closes it.
  _section(key, icon, title, count, body) {
    const l = lang(this._hass);
    const open = this._isOpen(key);
    return `<button class="section toggle" type="button" data-section="${key}" aria-expanded="${open}" title="${esc(t(l, open ? "show_less" : "show_more"))}">
        <ha-icon icon="${icon}"></ha-icon><span>${esc(title)}</span><span class="count">${esc(count)}</span>
        <svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M7.41 8.58L12 13.17l4.59-4.59L18 10l-6 6-6-6z"/></svg></button>
      ${open ? body : ""}`;
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div id="top"></div><div class="map" id="map" hidden></div><div id="rest"></div></ha-card>`;
    }
    const l = lang(this._hass);
    const device = this._device();
    const ents = device ? discover(this._hass, device) : {};
    if (!ents.status) {
      this.shadowRoot.getElementById("top").innerHTML = `<div class="empty">${esc(t(l, "no_device"))}</div>`;
      return;
    }
    this._ents = ents;
    const data = readData(this._hass, ents);
    data.aircraftTotal = data.aircraft.length;
    data.aircraft = filterAircraft(data.aircraft, this._config, data.aircraftSource);
    const tz = this._hass.locale?.time_zone === "server" ? this._hass.config?.time_zone : undefined;
    data.birds = data.birds.map((o) => {
      const days = daysAgo(o.date, new Date(), tz);
      return { ...o, days, when: whenText(l, days) };
    });
    data.flights = data.flights.map((f) => ({ ...f, reasonText: reasonText(l, f.reason), when: flightTime(this._hass, f) }));
    this._data = data;
    const title = this._config.title || t(l, "title");
    this.shadowRoot.getElementById("top").innerHTML = `
      <div class="header"><div class="title">${esc(title)}</div>${chip(l, data.status)}</div>
      <div class="sub reason">${esc(data.reason || t(l, `${data.status}_long`))}</div>`;
    this.shadowRoot.querySelector(".chip").addEventListener("click", () => moreInfo(this, ents.status));
    const sel = this._selected;
    const exists = sel?.startsWith("ac:")
      ? data.aircraft.some((a) => `ac:${a.hex}` === sel)
      : sel?.startsWith("bird:")
        ? data.birdSpecies.some((b) => `bird:${b.taxon}` === sel)
        : sel?.startsWith("fl:")
          ? data.flights.some((f) => `fl:${f.id}` === sel)
          : data.zones.some((z) => z.id === sel);
    if (sel && !exists) {
      this._selected = null;
    }
    this._updateMap(l, data);
    this._renderList();
  }

  _updateMap(l, data) {
    const holder = this.shadowRoot.getElementById("map");
    const show = this._config.show_map && Number.isFinite(data.lat) && Number.isFinite(data.lon);
    holder.hidden = !show;
    if (!show) return;
    const [rw, rh] = String(this._config.map_aspect_ratio || "4:3").split(":").map(Number);
    holder.style.aspectRatio = `${rw || 4} / ${rh || 3}`;
    if (!this._map) this._map = new AirspaceMap(holder, this);
    this._map.setOneFinger(this._config.touch_pan !== "two_fingers");
    const theme = this._config.map_theme;
    const dark = theme === "dark" || (theme !== "light" && Boolean(this._hass.themes?.darkMode));
    this._map.selected = this._selected;
    if (this._fullMap) this._fullMap.selected = this._selected;
    const key = [data.lat, data.lon, data.radius, data.updated, data.features.map((f) => `${f.id}:${f.properties.active}`).join(","),
      data.flights.map((f) => `${f.id}:${f.status}:${f.active}:${f.when}`).join(",")].join("|");
    const airKey = data.aircraft.map((a) => `${a.hex}:${a.lat}:${a.lon}:${a.altitude_m}:${a.trail?.length}:${a.route ? 1 : 0}:${flightPhase(a)}`).join(",");
    const aircraft = this._config.show_aircraft !== false;
    const trails = this._config.show_trails !== false;
    const link = data.aircraftSource === "receiver"
      ? esc(t(l, "attr_receiver"))
      : `${esc(t(l, "attr_adsbfi"))}: <a href="https://adsb.fi" target="_blank" rel="noopener">adsb.fi</a>`;
    const c = this._config;
    const birdKey = data.birds.map((o) => o.id).join(",");
    const birds = c.show_birds !== false;
    const flights = c.show_flights !== false;
    this._mapArgs = [
        { ...data, key, airKey, birdKey },
        { key: [dark, l, c.tile_url, c.map_zoom, c.legend, aircraft, trails, imperial(this._hass), c.show_zones, c.show_routes,
                c.aircraft_labels, birds, flights].join("|"),
          flights, flightAttribution: `${esc(t(l, "attr_flights"))}: <a href="https://sky.fintraffic.fi" target="_blank" rel="noopener">Fintraffic Sky</a> · `,
          birds, birdAttribution: `${esc(t(l, "attr_birds"))}: <a href="https://laji.fi" target="_blank" rel="noopener">laji.fi</a> · `,
          zones: c.show_zones !== false, routes: c.show_routes !== false, labels: c.aircraft_labels,
          dark, zoom: this._config.map_zoom, tile_url: this._config.tile_url, legend: this._config.legend, text: STRINGS[l],
          aircraft, trails, acAttribution: `${link} · `, altMax: altitudeText(this._hass, 12000),
          formatAlt: (m) => altitudeText(this._hass, m) },
    ];
    this._map.update(...this._mapArgs);
    this._fullMap?.update(...this._mapArgs);
  }

  /**
   * The map over the whole screen, where one finger always moves it. It lives on the
   * page body, outside the dashboard, so no card layout can clip it.
   */
  _openFullMap() {
    if (this._fullHost || !this._mapArgs) return;
    const host = document.createElement("div");
    host.setAttribute("data-fi-airspace-full-map", "");
    const root = host.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${STYLE}</style><div class="map"></div>`;
    document.body.appendChild(host);
    this._fullHost = host;
    this._fullMap = new AirspaceMap(root.querySelector(".map"), this, true);
    this._fullMap.view = this._map?.view ? { ...this._map.view } : null;
    this._fullMap.selected = this._selected;
    this._fullMap.update(...this._mapArgs);
    this._fullMap.el.focus();
  }

  _closeFullMap() {
    if (!this._fullHost) return;
    this._fullMap.destroy();
    this._fullHost.remove();
    this._fullHost = undefined;
    this._fullMap = undefined;
  }

  /** The selected aircraft, bird species or area in a few lines, for the full screen map. */
  _infoHtml(id) {
    const l = lang(this._hass);
    const hass = this._hass;
    const d = this._data;
    const box = (head, lines) =>
      `<div class="name">${head}</div>${lines.filter(Boolean).map((x) => `<div class="sub">${esc(x)}</div>`).join("")}`;
    const join = (...parts) => parts.filter(Boolean).join(" · ");
    if (id.startsWith("ac:")) {
      const a = d.aircraft.find((x) => `ac:${x.hex}` === id);
      if (!a) return "";
      return box(`${flag(l, a.country)} ${esc(acLabel(a))}`, [
        a.description || a.type || t(l, `ac_${a.kind}`),
        join(a.on_ground ? t(l, "on_ground") : altitudeText(hass, a.altitude_m, true), speedText(hass, a.speed_kmh)),
        (a.route?.airports || []).map((p) => p.location || p.name || p.iata || p.code).join(" – "),
        distanceText(hass, l, a.distance_km),
      ]);
    }
    if (id.startsWith("bird:")) {
      const s = d.birdSpecies.find((x) => `bird:${x.taxon}` === id);
      if (!s) return "";
      const latest = d.birds.find((o) => o.taxon === s.taxon);
      return box(esc(s.species), [
        join(t(l, "bird_obs", { n: formatNumber(hass, s.observations, 0) }), latest?.when || s.latest),
        distanceText(hass, l, s.distance_km),
      ]);
    }
    if (id.startsWith("fl:")) {
      const f = d.flights.find((x) => `fl:${x.id}` === id);
      if (!f) return "";
      return box(esc(f.reasonText || t(l, "kind_flight")), [
        join(t(l, `fs_${f.status}`), f.when),
        join(flightAltitude(hass, l, f), f.drone),
        distanceText(hass, l, f.distance_km),
      ]);
    }
    const z = d.zones.find((x) => x.id === id);
    if (!z) return "";
    return box(esc(z.name), [
      join(typeText(l, z), t(l, `kind_${colorKey(z)}`)),
      `${z.lower} – ${z.upper}`,
      validityText(hass, l, z),
      distanceText(hass, l, z.dist_km),
    ]);
  }

  _renderList() {
    const rest = this.shadowRoot.getElementById("rest");
    if (!this._data || !this._config.show_list) {
      rest.innerHTML = "";
      return;
    }
    const l = lang(this._hass);
    const hass = this._hass;
    const zones = this._data.zones.slice(0, Number(this._config.list_count) || 20);
    const notams = Object.fromEntries(this._data.notams.map((n) => [n.id, n]));
    const rows = zones
      .map((z) => {
        const sel = z.id === this._selected;
        const subParts = [typeText(l, z), validityText(hass, l, z)];
        let details = "";
        if (sel) {
          const texts = (z.notams || []).map((id) => notams[id]?.text).filter(Boolean);
          const message = texts.length ? texts.join("\n\n") : z.message;
          const link = z.source === "ais"
            ? `<a href="https://www.ais.fi/en/pre-flight-information-bulletins" target="_blank" rel="noopener">${esc(t(l, "link_ais"))}</a>`
            : `<a href="https://sky.fintraffic.fi/" target="_blank" rel="noopener">${esc(t(l, "link_uas"))}</a>`;
          details = `<div class="details">
              <span class="k">${esc(t(l, "type"))}</span><span>${esc(typeText(l, z))} · ${esc(t(l, `kind_${colorKey(z)}`))}</span>
              <span class="k">${esc(t(l, "heights"))}</span><span>${esc(z.lower)} – ${esc(z.upper)}</span>
              <span class="k">${esc(t(l, "period"))}</span><span>${esc(validityText(hass, l, z))}</span>
              <span class="k">${esc(t(l, "distance"))}</span><span>${esc(distanceText(hass, l, z.dist_km))}</span>
              ${z.notams?.length ? `<span class="k">${esc(t(l, "notams"))}</span><span>${esc(z.notams.join(", "))}</span>` : ""}
            </div>
            ${message ? `<div class="msg">${esc(message)}</div>` : ""}
            <div class="links">${link}</div>`;
        }
        return `<div class="row${sel ? " selected" : ""}" data-zone="${esc(z.id)}" style="--c:${zoneColor(z)}">
            <div class="top"><span class="dot"></span><span class="name">${esc(z.name)}</span>
              ${z.new_area ? `<span class="tag">${esc(t(l, "new"))}</span>` : ""}
              <span class="dist">${esc(distanceText(hass, l, z.dist_km))}</span></div>
            <div class="sub">${esc(subParts.join(" · "))}</div>${details}</div>`;
      })
      .join("");
    const zonesBody = `<div class="list">${rows || `<div class="empty">${esc(t(l, "none"))}</div>`}</div>`;
    rest.innerHTML = `${this._section("zones", "mdi:shield-airplane", t(l, "zones_list"), formatNumber(hass, this._data.zones.length, 0), zonesBody)}
      ${this._aircraftList(l)}
      ${this._flightList(l)}
      ${this._birdList(l)}
      <div class="footer">${esc(t(l, "items", { n: this._data.zones.length }))} · ${esc(t(l, "disclaimer"))}</div>`;
    rest.querySelectorAll(".section.toggle").forEach((btn) => btn.addEventListener("click", () => {
      const key = btn.dataset.section;
      this._setOpen(key, !this._isOpen(key));
      this._renderList();
    }));
    rest.querySelectorAll(".row").forEach((row) => row.addEventListener("click", (ev) => {
      if (ev.target.closest("a")) return;
      this._select(row.dataset.zone ?? (row.dataset.ac ? `ac:${row.dataset.ac}` : row.dataset.flight ? `fl:${row.dataset.flight}` : `bird:${row.dataset.bird}`));
    }));
  }

  _flightList(l) {
    const d = this._data;
    if (!d.hasFlights || this._config.show_flights === false) return "";
    const hass = this._hass;
    const head = (body) => this._section("flights", "mdi:quadcopter", t(l, "flights"), d.flightsOk ? formatNumber(hass, d.flightCount, 0) : "–", body);
    if (!d.flightsOk) return head(`<div class="list"><div class="empty">${esc(t(l, "flights_off"))}</div></div>`);
    const shown = d.flights.slice(0, Number(this._config.flight_count) || 10);
    if (!shown.length) return head(`<div class="list"><div class="empty">${esc(t(l, "flights_none"))}</div></div>`);
    const rows = shown
      .map((f) => {
        const sel = `fl:${f.id}` === this._selected;
        const row = (k, v) => (v ? `<span class="k">${esc(t(l, k))}</span><span>${esc(v)}</span>` : "");
        const details = sel
          ? `<div class="details">
              ${row("status_label", t(l, `fs_${f.status}`))}
              ${row("period", f.when)}
              ${row("altitude", flightAltitude(hass, l, f))}
              ${row("drone_model", f.drone)}
              ${row("reason", f.reasonText)}
              ${row("distance", distanceText(hass, l, f.distance_km))}
            </div>
            <div class="links"><a href="https://sky.fintraffic.fi/" target="_blank" rel="noopener">${esc(t(l, "link_uas"))}</a></div>`
          : "";
        return `<div class="row${sel ? " selected" : ""}" data-flight="${esc(f.id)}" style="--c:${FLIGHT_COLOR}">
            <div class="top"><span class="dot"></span><span class="name">${esc(f.reasonText || t(l, "kind_flight"))}</span>
              ${f.active ? `<span class="tag">${esc(t(l, "flight_now"))}</span>` : ""}
              <span class="dist">${esc(distanceText(hass, l, f.distance_km))}</span></div>
            <div class="sub">${esc([t(l, `fs_${f.status}`), f.when, flightAltitude(hass, l, f)].filter(Boolean).join(" · "))}</div>${details}</div>`;
      })
      .join("");
    return head(`<div class="list">${rows}</div>`);
  }

  _birdList(l) {
    const d = this._data;
    if (!d.hasBirds || this._config.show_birds === false) return "";
    const hass = this._hass;
    const head = (body) => this._section("birds", "mdi:bird", t(l, "birds"), d.birdsOk ? formatNumber(hass, d.birdSpecies.length, 0) : "–", body);
    if (!d.birdsOk) return head(`<div class="list"><div class="empty">${esc(t(l, "birds_off"))}</div></div>`);
    const shown = d.birdSpecies.slice(0, Number(this._config.bird_count) || 10);
    if (!shown.length) return head(`<div class="list"><div class="empty">${esc(t(l, "birds_none"))}</div></div>`);
    const rows = shown
      .map((s) => {
        const sel = `bird:${s.taxon}` === this._selected;
        const obs = d.birds.filter((o) => o.taxon === s.taxon);
        const latest = obs[0];
        const when = latest?.when || s.latest;
        const subParts = [
          t(l, "bird_obs", { n: formatNumber(hass, s.observations, 0) }),
          s.individuals ? t(l, "bird_ind", { n: formatNumber(hass, s.individuals, 0) }) : "",
          when,
        ].filter(Boolean);
        let details = "";
        if (sel) {
          const lines = obs
            .slice(0, 6)
            .map((o) => `<span class="k">${esc(o.when)}</span><span>${esc([o.municipality, distanceText(hass, l, o.distance_km), o.count ? t(l, "bird_ind", { n: o.count }) : ""].filter(Boolean).join(" · "))}</span>`)
            .join("");
          details = `<div class="details">
              ${s.scientific_name ? `<span class="k">${esc(t(l, "scientific"))}</span><span><i>${esc(s.scientific_name)}</i></span>` : ""}
              ${lines}
            </div>
            <div class="links"><a href="https://laji.fi/taxon/${encodeURIComponent(s.taxon)}" target="_blank" rel="noopener">${esc(t(l, "link_taxon"))}</a></div>`;
        }
        return `<div class="row${sel ? " selected" : ""}" data-bird="${esc(s.taxon)}" style="--c:${birdColor(latest?.days)}">
            <div class="top"><span class="dot"></span><span class="name">${esc(s.species)}</span>
              <span class="dist">${esc(distanceText(hass, l, s.distance_km))}</span></div>
            <div class="sub">${esc(subParts.join(" · "))}</div>${details}</div>`;
      })
      .join("");
    return head(`<div class="list">${rows}</div>`);
  }

  _aircraftList(l) {
    const d = this._data;
    if (!d.hasAircraft || this._config.show_aircraft === false || this._config.show_aircraft_list === false) return "";
    const hass = this._hass;
    const count = d.aircraftCount ?? 0;
    // With a kind or altitude filter: shown / all within the radius.
    const filtered = d.aircraft.length < d.aircraftTotal
      ? `${formatNumber(hass, d.aircraft.length, 0)} / ${formatNumber(hass, count, 0)}`
      : formatNumber(hass, count, 0);
    const head = (body) => this._section("aircraft", "mdi:airplane", t(l, "aircraft"), d.aircraftOk ? filtered : "–", body);
    if (!d.aircraftOk) return head(`<div class="list"><div class="empty">${esc(t(l, "aircraft_off"))}</div></div>`);
    const shown = d.aircraft.slice(0, Number(this._config.aircraft_count) || 10);
    if (!shown.length) return head(`<div class="list"><div class="empty">${esc(t(l, "aircraft_none"))}</div></div>`);
    const rows = shown
      .map((a) => {
        const sel = `ac:${a.hex}` === this._selected;
        const kind = t(l, `ac_${a.kind}`);
        const alt = a.on_ground ? t(l, "on_ground") : altitudeText(hass, a.altitude_m);
        const ports = a.route?.airports || [];
        const route = ports.map((p) => `<span class="route">${flag(l, p.country)}${esc(p.iata || p.code)}</span>`).join(" – ");
        const subParts = [esc(a.description || a.type || kind), esc(alt), route].filter(Boolean);
        const tags = [
          a.emergency ? `<span class="tag sos">${esc(t(l, "emergency"))}</span>` : "",
          a.kind === "helicopter" ? `<span class="tag heli">${esc(kind)}</span>` : "",
          a.military ? `<span class="tag mil">${esc(t(l, "military"))}</span>` : "",
        ].join("");
        let details = "";
        if (sel) {
          const routeLong = ports
            .map((p) => `<span class="route">${flag(l, p.country)}${esc(p.iata || p.code)}</span>${p.location || p.name ? ` (${esc(p.location || p.name)})` : ""}`)
            .join(" – ");
          const dir = Number.isFinite(Number(a.bearing)) ? ` · ${COMPASS[Math.round(Number(a.bearing) / 45) % 8]}` : "";
          const rowHtml = (k, html) => (html ? `<span class="k">${esc(t(l, k))}</span><span>${html}</span>` : "");
          const row = (k, v) => rowHtml(k, esc(v));
          details = `<div class="details">
              ${row("type", [kind, a.description || a.type].filter(Boolean).join(" · "))}
              ${row("registration", a.registration)}
              ${row("country", a.country ? countryName(l, a.country) : "")}
              ${row("altitude", a.on_ground ? t(l, "on_ground") : altitudeText(hass, a.altitude_m, true))}
              ${row("vrate", a.on_ground ? "" : verticalText(hass, l, a.vertical_rate_ms))}
              ${row("selected_alt", a.on_ground ? "" : altitudeText(hass, a.selected_altitude_m, true))}
              ${row("speed", speedText(hass, a.speed_kmh))}
              ${row("heading", Number.isFinite(Number(a.track)) ? `${formatNumber(hass, a.track, 0)}°` : "")}
              ${row("wind", windText(hass, a.wind_speed_ms, a.wind_bearing))}
              ${row("oat", temperatureText(hass, a.outside_temperature_c))}
              ${rowHtml("route", routeLong)}
              ${row("distance", `${distanceText(hass, l, a.distance_km)}${dir}`)}
              ${row("squawk", a.squawk)}
            </div>
            ${routeLong ? `<div class="sub note">${esc(t(l, "route_note"))}</div>` : ""}
            <div class="links"><a href="https://globe.adsb.fi/?icao=${encodeURIComponent(a.hex)}" target="_blank" rel="noopener">${esc(t(l, "link_track"))}</a></div>`;
        }
        return `<div class="row${sel ? " selected" : ""}" data-ac="${esc(a.hex)}" style="--c:${altColor(a.altitude_m, a.on_ground)}">
            <div class="top"><span class="dot"></span>${phaseIcon(a, STRINGS[l])}${flag(l, a.country)}<span class="name">${esc(acLabel(a))}</span>${tags}
              <span class="dist">${esc(distanceText(hass, l, a.distance_km))}</span></div>
            <div class="sub">${subParts.join(" · ")}</div>${details}</div>`;
      })
      .join("");
    return head(`<div class="list">${rows}</div>`);
  }

  disconnectedCallback() {
    this._closeFullMap();
    this._map?.destroy();
    this._map = undefined;
    const holder = this.shadowRoot?.getElementById("map");
    if (holder) holder.innerHTML = "";
  }
}

const STATUS_STYLE = `
  ha-card { padding: 16px; cursor: pointer; border-left: 6px solid var(--s); }
  .top { display: flex; align-items: center; gap: 12px; }
  .icon { width: 44px; height: 44px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
          background: var(--s); color: #fff; flex: none; }
  .icon ha-icon { --mdc-icon-size: 26px; }
  .state { font-size: 1.35em; font-weight: 600; }
  .sub { font-size: 0.85em; color: var(--secondary-text-color); }
  .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(72px, 1fr)); gap: 8px; margin-top: 12px; }
  .stat .v { font-size: 1.15em; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .stat .l { font-size: 0.72em; color: var(--secondary-text-color); }
`;

class FiAirspaceStatusCard extends BaseCard {
  static defaults = { show_stats: true };

  static getConfigElement() {
    const el = document.createElement("fi-airspace-card-editor");
    el.kind = "status";
    return el;
  }

  getCardSize() {
    return this._config?.show_stats === false ? 2 : 3;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 3, rows: "auto" };
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `<style>${STATUS_STYLE}</style><ha-card></ha-card>`;
      this.shadowRoot.querySelector("ha-card").addEventListener("click", () => moreInfo(this, this._ents?.status));
    }
    const card = this.shadowRoot.querySelector("ha-card");
    const l = lang(this._hass);
    const device = this._device();
    const ents = device ? discover(this._hass, device) : {};
    if (!ents.status) {
      card.innerHTML = `<div class="sub">${esc(t(l, "no_device"))}</div>`;
      return;
    }
    this._ents = ents;
    const d = readData(this._hass, ents);
    const hass = this._hass;
    card.style.setProperty("--s", STATUS_COLORS[d.status] || "#757575");
    const sub = d.reason || t(l, `${d.status}_long`);
    const until = d.validUntil ? ` · ${t(l, "until", { t: formatDateTime(hass, d.validUntil) })}` : "";
    const stats = this._config.show_stats
      ? `<div class="stats">
          <div class="stat"><div class="v">${d.nearest ? esc(distanceText(hass, l, d.nearest.distance_km)) : "–"}</div>
            <div class="l">${esc(t(l, "nearest"))}${d.nearest ? `: ${esc(d.nearest.name)}` : ""}</div></div>
          <div class="stat"><div class="v">${d.activeCount ?? "–"}</div><div class="l">${esc(t(l, "zones"))}</div></div>
          <div class="stat"><div class="v">${d.notamCount ?? "–"}</div><div class="l">${esc(t(l, "notam_count"))}</div></div>
          ${d.hasAircraft ? `<div class="stat"><div class="v">${d.aircraftCount ?? "–"}</div><div class="l">${esc(t(l, "aircraft_short"))}</div></div>` : ""}
          ${d.hasFlights ? `<div class="stat"><div class="v">${d.flightCount ?? "–"}</div><div class="l">${esc(t(l, "flights_short"))}</div></div>` : ""}
          ${d.hasBirds ? `<div class="stat"><div class="v">${d.birdsOk ? esc(formatNumber(hass, d.birdSpecies.length, 0)) : "–"}</div><div class="l">${esc(t(l, "birds_short"))}</div></div>` : ""}
        </div>`
      : "";
    card.innerHTML = `<div class="top"><div class="icon"><ha-icon icon="${STATUS_ICONS[d.status] || "mdi:help"}"></ha-icon></div>
        <div><div class="state">${esc(this._config.title || t(l, d.status))}</div>
        <div class="sub">${esc(this._config.title ? `${t(l, d.status)} · ${sub}` : sub)}${esc(until)}</div></div></div>${stats}`;
  }
}

class FiAirspaceCardEditor extends HTMLElement {
  static schemas = {
    map: [
      { name: "device_id", selector: { device: { integration: DOMAIN } } },
      { name: "title", selector: { text: {} } },
      { name: "show_map", selector: { boolean: {} } },
      { name: "legend", selector: { boolean: {} } },
      { name: "show_list", selector: { boolean: {} } },
      { name: "list_count", selector: { number: { min: 1, max: 50, mode: "box" } } },
      { name: "zones_open", selector: { boolean: {} } },
      { name: "map_aspect_ratio", selector: { select: { mode: "dropdown", options: ["4:3", "16:9", "1:1", "3:4", "2:1"] } } },
      { name: "map_theme", selector: { select: { mode: "dropdown", options: ["auto", "light", "dark"] } } },
      { name: "touch_pan", selector: { select: { mode: "dropdown", options: ["one_finger", "two_fingers"] } } },
      { name: "map_zoom", selector: { number: { min: MIN_ZOOM, max: MAX_ZOOM, mode: "box" } } },
      { name: "tile_url", selector: { text: {} } },
      { name: "show_zones", selector: { boolean: {} } },
      {
        type: "expandable", name: "", flatten: true, section: "aircraft", icon: "mdi:airplane",
        schema: [
          { name: "show_aircraft", selector: { boolean: {} } },
          { name: "show_planes", selector: { boolean: {} } },
          { name: "show_helicopters", selector: { boolean: {} } },
          { name: "show_other_aircraft", selector: { boolean: {} } },
          { name: "aircraft_max_altitude", selector: { number: { min: 100, max: 13000, step: 100, mode: "box", unit_of_measurement: "m" } } },
          { name: "show_trails", selector: { boolean: {} } },
          { name: "trail_minutes", selector: { number: { min: 1, max: 15, step: 1, mode: "slider", unit_of_measurement: "min" } } },
          { name: "show_routes", selector: { boolean: {} } },
          { name: "aircraft_labels", selector: { select: { mode: "dropdown", options: [{ value: "auto", label: "Auto" }, { value: "always", label: "Aina / Always / Alltid" }, { value: "never", label: "Ei / Never / Aldrig" }] } } },
          { name: "show_aircraft_list", selector: { boolean: {} } },
          { name: "aircraft_count", selector: { number: { min: 1, max: 40, mode: "box" } } },
          { name: "aircraft_open", selector: { boolean: {} } },
        ],
      },
      {
        type: "expandable", name: "", flatten: true, section: "flights", icon: "mdi:quadcopter",
        schema: [
          { name: "show_flights", selector: { boolean: {} } },
          { name: "flight_count", selector: { number: { min: 1, max: 50, mode: "box" } } },
          { name: "flights_open", selector: { boolean: {} } },
        ],
      },
      {
        type: "expandable", name: "", flatten: true, section: "birds", icon: "mdi:bird",
        schema: [
          { name: "show_birds", selector: { boolean: {} } },
          { name: "bird_count", selector: { number: { min: 1, max: 50, mode: "box" } } },
          { name: "birds_open", selector: { boolean: {} } },
        ],
      },
    ],
    status: [
      { name: "device_id", selector: { device: { integration: DOMAIN } } },
      { name: "title", selector: { text: {} } },
      { name: "show_stats", selector: { boolean: {} } },
    ],
  };

  static labels = {
    en: { device_id: "Location", title: "Title", show_map: "Show map", legend: "Show legend", show_list: "Show list", list_count: "Areas in the list", map_aspect_ratio: "Map shape", map_theme: "Map style", touch_pan: "Moving the map on a phone", map_zoom: "Map zoom (empty = fit the radius)", tile_url: "Own map tiles URL (optional)", show_stats: "Show nearest restriction and counts", show_aircraft: "Show aircraft", show_trails: "Show flight trails", aircraft_count: "Aircraft in the list", show_zones: "Show areas on the map", show_planes: "Aeroplanes", show_helicopters: "Helicopters", show_other_aircraft: "Gliders, balloons, ultralights and others", aircraft_max_altitude: "Only aircraft below (empty = all)", trail_minutes: "Trail length", show_routes: "Show the selected aircraft's route", aircraft_labels: "Labels on the map (auto = up to 12 aircraft)", show_aircraft_list: "Show aircraft list", section_aircraft: "Aircraft", section_flights: "Announced drone flights", show_flights: "Show drone flights", flight_count: "Drone flights in the list", flights_open: "Drone flight list open at start", section_birds: "Birds", show_birds: "Show bird observations", bird_count: "Species in the list", zones_open: "Areas list open at start", aircraft_open: "Aircraft list open at start", birds_open: "Bird list open at start" },
    fi: { device_id: "Sijainti", title: "Otsikko", show_map: "Näytä kartta", legend: "Näytä selite", show_list: "Näytä lista", list_count: "Alueita listassa", map_aspect_ratio: "Kartan muoto", map_theme: "Kartan tyyli", touch_pan: "Kartan liikutus puhelimella", map_zoom: "Kartan zoomaus (tyhjä = säde mahtuu)", tile_url: "Oma karttapalvelin (valinnainen)", show_stats: "Näytä lähin rajoitus ja määrät", show_aircraft: "Näytä lentokoneet", show_trails: "Näytä lentojäljet", aircraft_count: "Koneita listassa", show_zones: "Näytä alueet kartalla", show_planes: "Lentokoneet", show_helicopters: "Helikopterit", show_other_aircraft: "Purjekoneet, pallot, ultrakevyet ja muut", aircraft_max_altitude: "Vain tätä matalammalla (tyhjä = kaikki)", trail_minutes: "Lentojäljen pituus", show_routes: "Näytä valitun koneen reitti", aircraft_labels: "Nimet kartalla (auto = enintään 12 konetta)", show_aircraft_list: "Näytä konelista", section_aircraft: "Lentokoneet ja helikopterit", section_flights: "Droonien lennätysilmoitukset", show_flights: "Näytä lennätysilmoitukset", flight_count: "Ilmoituksia listassa", flights_open: "Ilmoituslista auki aluksi", section_birds: "Linnut", show_birds: "Näytä lintuhavainnot", bird_count: "Lajeja listassa", zones_open: "Aluelista auki aluksi", aircraft_open: "Konelista auki aluksi", birds_open: "Lintulista auki aluksi" },
    sv: { device_id: "Plats", title: "Rubrik", show_map: "Visa karta", legend: "Visa teckenförklaring", show_list: "Visa lista", list_count: "Områden i listan", map_aspect_ratio: "Kartans form", map_theme: "Kartstil", touch_pan: "Flytta kartan på telefonen", map_zoom: "Kartans zoom (tomt = radien ryms)", tile_url: "Egen kartserver (valfri)", show_stats: "Visa närmaste begränsning och antal", show_aircraft: "Visa flygplan", show_trails: "Visa flygspår", aircraft_count: "Flygplan i listan", show_zones: "Visa områden på kartan", show_planes: "Flygplan", show_helicopters: "Helikoptrar", show_other_aircraft: "Segelflyg, ballonger, ultralätta och andra", aircraft_max_altitude: "Bara under (tomt = alla)", trail_minutes: "Spårets längd", show_routes: "Visa det valda flygplanets rutt", aircraft_labels: "Namn på kartan (auto = högst 12 flygplan)", show_aircraft_list: "Visa flygplanslista", section_aircraft: "Flygplan och helikoptrar", section_flights: "Anmälda drönarflygningar", show_flights: "Visa drönarflygningar", flight_count: "Drönarflygningar i listan", flights_open: "Drönarlistan öppen från början", section_birds: "Fåglar", show_birds: "Visa fågelobservationer", bird_count: "Arter i listan", zones_open: "Områdeslistan öppen från början", aircraft_open: "Flygplanslistan öppen från början", birds_open: "Fågellistan öppen från början" },
  };

  static touchPan = {
    en: { one_finger: "One finger", two_fingers: "Two fingers", help: "One finger: the page does not scroll when you swipe on the map. Two fingers: one finger scrolls the page." },
    fi: { one_finger: "Yhdellä sormella", two_fingers: "Kahdella sormella", help: "Yhdellä sormella: sivu ei vieri, kun pyyhkäiset kartan päällä. Kahdella sormella: yksi sormi vierittää sivua." },
    sv: { one_finger: "Med ett finger", two_fingers: "Med två fingrar", help: "Med ett finger: sidan rullar inte när du sveper på kartan. Med två fingrar: ett finger rullar sidan." },
  };

  // A list needs its feature turned on in the integration; its switch here only hides it.
  static featureOff = {
    en: {
      show_flights: "Not on for this location. First turn on “Announced drone flights” in the integration's settings.",
      show_birds: "Not on for this location. First turn on “Bird observations” in the integration's settings.",
    },
    fi: {
      show_flights: "Ei päällä tässä sijainnissa. Kytke ensin ”Droonien lennätysilmoitukset” päälle integraation asetuksissa.",
      show_birds: "Ei päällä tässä sijainnissa. Kytke ensin ”Lintuhavainnot” päälle integraation asetuksissa.",
    },
    sv: {
      show_flights: "Inte på för den här platsen. Slå först på ”Announced drone flights” i integrationens inställningar.",
      show_birds: "Inte på för den här platsen. Slå först på ”Bird observations” i integrationens inställningar.",
    },
  };

  _helper(name, l) {
    const key = { show_flights: "drone_flights", show_birds: "bird_observations" }[name];
    if (!key) return undefined;
    const device = this._config.device_id || findLocations(this._hass)[0];
    const ents = device ? discover(this._hass, device) : {};
    if (!ents.status || ents[key]) return undefined;
    return (FiAirspaceCardEditor.featureOff[l] || FiAirspaceCardEditor.featureOff.en)[name];
  }

  // The radius belongs to the integration, not to the card: say where to change it.
  static radiusNote = {
    en: { now: "Radius now {km} km.", text: "Change the size of the area in the integration's settings: open them, press {configure} for the location and resize the circle on the map (1–100 km).", configure: "Configure", link: "Open the integration's settings" },
    fi: { now: "Säde on nyt {km} km.", text: "Alueen koko muutetaan integraation asetuksissa: avaa ne, paina sijainnin kohdalta {configure} ja muuta ympyrän kokoa kartalla (1–100 km).", configure: "Määritä", link: "Avaa integraation asetukset" },
    sv: { now: "Radien är nu {km} km.", text: "Områdets storlek ändras i integrationens inställningar: öppna dem, tryck på {configure} vid platsen och ändra cirkelns storlek på kartan (1–100 km).", configure: "Konfigurera", link: "Öppna integrationens inställningar" },
  };

  _note(l) {
    const s = FiAirspaceCardEditor.radiusNote[l] || FiAirspaceCardEditor.radiusNote.en;
    const device = this._config.device_id || findLocations(this._hass)[0];
    const geo = this._hass.states?.[discover(this._hass, device).geojson]?.attributes?.geojson;
    const km = Number(geo?.properties?.radius_km);
    // Home Assistant's own word for the button, when it has been loaded.
    const configure = this._hass.localize?.("ui.panel.config.integrations.config_entry.configure") || s.configure;
    const now = km ? `${esc(s.now.replace("{km}", formatNumber(this._hass, km, 1)))} ` : "";
    // A new tab, so that unsaved changes in the card editor are not lost.
    return `${now}${esc(s.text).replace("{configure}", `<b>${esc(configure)}</b>`)}
      <a href="/config/integrations/integration/${DOMAIN}" target="_blank" rel="noopener" style="color: var(--primary-color)">${esc(s.link)}</a>`;
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  setConfig(config) {
    this._config = config;
    this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    const l = lang(this._hass);
    const kind = this.kind || "map";
    const touchPan = FiAirspaceCardEditor.touchPan[l] || FiAirspaceCardEditor.touchPan.en;
    if (!this._forms) {
      const labels = FiAirspaceCardEditor.labels[l] || FiAirspaceCardEditor.labels.en;
      const makeForm = () => {
        const form = document.createElement("ha-form");
        form.computeLabel = (s) => (s.section ? labels[`section_${s.section}`] : labels[s.name] || s.name);
        form.computeHelper = (s) => (s.name === "touch_pan" ? touchPan.help : this._helper(s.name, l));
        form.addEventListener("value-changed", (ev) => {
          ev.stopPropagation();
          this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true }));
        });
        return form;
      };
      // The location in a form of its own, so that the note about its radius comes right under it.
      this._forms = [makeForm(), makeForm()];
      this._noteEl = document.createElement("div");
      this._noteEl.style.cssText = "margin: 8px 0 24px; font-size: 0.9em; line-height: 1.4; color: var(--secondary-text-color)";
      this.append(this._forms[0], this._noteEl, this._forms[1]);
    }
    const defaults = kind === "map" ? FiAirspaceCard.defaults : FiAirspaceStatusCard.defaults;
    const [location, ...rest] = FiAirspaceCardEditor.schemas[kind];
    this._schemas ??= [
      [location],
      rest.map((s) =>
        s.name === "touch_pan"
          ? { ...s, selector: { select: { mode: "dropdown", options: s.selector.select.options.map((value) => ({ value, label: touchPan[value] })) } } }
          : s,
      ),
    ];
    this._forms.forEach((form, i) => {
      form.hass = this._hass;
      form.schema = this._schemas[i];
      form.data = { ...defaults, ...this._config };
    });
    const note = this._note(l);
    // Only when it changes, so that a state update does not replace the link under the pointer.
    if (note !== this._noteText) {
      this._noteText = note;
      this._noteEl.innerHTML = note;
    }
  }
}

const registerCard = () => {
  if (customElements.get("fi-airspace-card")) return;
  customElements.define("fi-airspace-card", FiAirspaceCard);
  customElements.define("fi-airspace-status-card", FiAirspaceStatusCard);
  customElements.define("fi-airspace-card-editor", FiAirspaceCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push(
    {
      type: "fi-airspace-card",
      name: "Suomen ilmatila: kartta / airspace map",
      description: "Drone zones, NOTAM restrictions, nearby aircraft, announced drone flights and bird observations on a map, with lists and details.",
      preview: true,
      documentationURL: "https://github.com/PilcQ/ha-fi-airspace",
    },
    {
      type: "fi-airspace-status-card",
      name: "Suomen ilmatila: tila / airspace status",
      description: "Free, caution or restricted at a location, with the nearest restriction.",
      preview: true,
      documentationURL: "https://github.com/PilcQ/ha-fi-airspace",
    },
  );
  console.info(`%c FI-AIRSPACE-CARD %c ${CARD_VERSION} `, "color:#fff;background:#0b5394;font-weight:700", "color:#0b5394;background:#fff");
};

// Home Assistant swaps window.customElements for its own registry while it starts, and a
// card defined before that is lost ("Custom element doesn't exist"). So wait for the app.
if (document.querySelector("home-assistant") && !customElements.get("home-assistant")) {
  customElements.whenDefined("home-assistant").then(registerCard);
} else {
  registerCard();
}
