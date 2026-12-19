/**
 * Suomen ilmatila – dashboard cards for the fi_airspace integration:
 * https://github.com/PilcQ/ha-fi-airspace
 *
 * - custom:fi-airspace-card         map of the zones, a list by distance and each zone's details
 * - custom:fi-airspace-status-card  a compact tile: free / caution / restricted and the nearest restriction
 */

const CARD_VERSION = "0.1.0";
const DOMAIN = "fi_airspace";

export const COLORS = {
  prohibited: "#d32f2f",
  restricted: "#e64a19",
  uas: "#f9a825",
  conditional: "#43a047",
  danger: "#757575",
};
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
    zoom_in: "Zoom in", zoom_out: "Zoom out", recenter: "Back to the area",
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
    zoom_in: "Lähennä", zoom_out: "Loitonna", recenter: "Takaisin alueeseen",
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
    zoom_in: "Zooma in", zoom_out: "Zooma ut", recenter: "Tillbaka till området",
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
  };
}

// --- OpenStreetMap map (same approach as the Baltic Marine map card) ---------
// No libraries: tiles are plain images in Web Mercator, the radius an SVG
// layer and the pins HTML on top.

const TILE = 256;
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
  .map.dark { background: #262b30; }
  .map[hidden] { display: none; }
  .map:active { cursor: grabbing; }
  .map .tiles, .map .pins, .map svg { position: absolute; inset: 0; }
  .map .tiles img { position: absolute; top: 0; left: 0; width: ${TILE}px; height: ${TILE}px; pointer-events: none; }
  .map .tiles img.missing { visibility: hidden; }
  .map.dark:not(.own-tiles) .tiles img { filter: invert(1) hue-rotate(180deg) brightness(0.9) contrast(0.9); }
  .map svg { width: 100%; height: 100%; pointer-events: none; overflow: visible; }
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
  .map .popup { position: absolute; z-index: 3; min-width: 170px; max-width: 240px; padding: 10px 12px; border-radius: 12px;
                background: var(--card-background-color, #fff); color: var(--primary-text-color);
                box-shadow: 0 4px 16px rgba(0,0,0,.3); cursor: default; font-size: 0.88em; }
  .map .popup .pname { display: flex; align-items: center; gap: 6px; font-weight: 600; }
  .map .popup .more { margin-top: 8px; width: 100%; padding: 6px; box-shadow: none;
                      background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
  .map .attr { position: absolute; z-index: 2; right: 0; bottom: 0; padding: 1px 6px; font-size: 10px;
               background: rgba(255,255,255,.75); color: #333; border-top-left-radius: 6px; }
  .map .attr a { color: inherit; }
  .map.dark .attr { background: rgba(0,0,0,.55); color: #ddd; }
  .map [hidden] { display: none !important; }
`;

/** The map inside the airspace card: tiles, the radius, the zones as SVG polygons and the home. */
class AirspaceMap {
  constructor(el, card) {
    this.el = el;
    this.card = card;
    this.tiles = new Map(); // "z/x/y" -> <img>
    this.view = null; // {lat, lon, z}; null = fit the area
    this.selected = null; // zone id
    el.tabIndex = 0;
    el.innerHTML = `<div class="tiles"></div><svg></svg><div class="pins"></div><div class="legend"></div>
      <div class="controls">
        <button class="zin" type="button">+</button>
        <button class="zout" type="button">−</button>
        <button class="fit" type="button"><ha-icon icon="mdi:crosshairs-gps"></ha-icon></button>
      </div>
      <div class="attr">${OSM_ATTRIBUTION}</div>`;
    el.querySelector(".zin").addEventListener("click", () => this.zoomBy(1));
    el.querySelector(".zout").addEventListener("click", () => this.zoomBy(-1));
    el.querySelector(".fit").addEventListener("click", () => {
      this.view = null;
      this.draw();
    });
    el.addEventListener("dblclick", (ev) => {
      if (ev.target.closest(".controls, .popup")) return;
      const r = el.getBoundingClientRect();
      this.zoomBy(1, ev.clientX - r.left, ev.clientY - r.top);
    });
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
      else if (ev.key === "Escape") this.card._select(null);
    });
    this.setupDrag();
    this.resize = new ResizeObserver(() => this.draw());
    this.resize.observe(el);
  }

  setupDrag() {
    const el = this.el;
    const pointers = new Map();
    let moved = false;
    let pinch = null;
    let downTarget = null;
    el.addEventListener("pointerdown", (ev) => {
      if (ev.target.closest(".controls, .popup, .attr")) return;
      pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
      moved = false;
      downTarget = ev.composedPath()[0];
      // Touch: one finger scrolls the dashboard (touch-action: pan-y), two pan and zoom.
      if (ev.pointerType !== "touch" || pointers.size === 2) el.setPointerCapture(ev.pointerId);
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinch = { d: Math.hypot(a.x - b.x, a.y - b.y) };
      }
    });
    el.addEventListener("pointermove", (ev) => {
      const prev = pointers.get(ev.pointerId);
      if (!prev) return;
      if (ev.pointerType === "touch" && pointers.size < 2) return;
      const cur = { x: ev.clientX, y: ev.clientY };
      pointers.set(ev.pointerId, cur);
      if (pointers.size === 2 && pinch) {
        const [a, b] = [...pointers.values()];
        const d = Math.hypot(a.x - b.x, a.y - b.y);
        if (Math.abs(Math.log2(d / pinch.d)) >= 0.6) {
          const r = el.getBoundingClientRect();
          this.zoomBy(d > pinch.d ? 1 : -1, (a.x + b.x) / 2 - r.left, (a.y + b.y) / 2 - r.top);
          pinch.d = d;
        }
        moved = true;
        return;
      }
      const dx = cur.x - prev.x;
      const dy = cur.y - prev.y;
      if (!moved && Math.hypot(dx, dy) < 3) {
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
        const zone = downTarget?.closest?.("[data-zone]");
        this.card._select(zone ? zone.dataset.zone : null);
      }
    };
    el.addEventListener("pointerup", end);
    el.addEventListener("pointercancel", end);
  }

  update(data, options) {
    const changed = data.key !== this.data?.key;
    this.data = data;
    this.options = options;
    if (changed || options.key !== this.optionsKey) {
      this.optionsKey = options.key;
      this.draw();
    }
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

  select(zoneId) {
    this.selected = zoneId;
    this.drawZones();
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
    this.el.classList.toggle("dark", this.options.dark);
    this.el.classList.toggle("own-tiles", Boolean(this.options.tile_url));
    const tr = this.options.text;
    this.el.querySelector(".zin").title = tr.zoom_in;
    this.el.querySelector(".zout").title = tr.zoom_out;
    this.el.querySelector(".fit").title = tr.recenter;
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
          img.addEventListener("error", () => img.classList.add("missing"));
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
    const shapes = order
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
    this.el.querySelector("svg").innerHTML = radius + shapes;
    this.el.querySelector(".pins").innerHTML = `<div class="home" style="transform: translate(${o.x.toFixed(1)}px, ${o.y.toFixed(1)}px)"><span><ha-icon icon="mdi:home"></ha-icon></span></div>`;
    const kinds = [...new Set(d.features.map((f) => colorKey(f.properties)))];
    const legend = this.el.querySelector(".legend");
    legend.hidden = !this.options.legend || !kinds.length;
    legend.innerHTML = kinds
      .map((k) => `<span><i style="background:${COLORS[k]}"></i>${esc(this.options.text[`kind_${k}`])}</span>`)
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
  .row .name { flex: 1; min-width: 0; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .row .dist { font-weight: 600; white-space: nowrap; }
  .row .sub { margin-left: 18px; }
  .tag { font-size: 0.7em; font-weight: 700; padding: 1px 6px; border-radius: 6px; background: #ffb300; color: #222; }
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
  .map .legend { position: absolute; z-index: 2; top: 8px; left: 8px; max-width: 60%; display: flex; flex-wrap: wrap; gap: 4px 10px;
                 padding: 4px 8px; border-radius: 8px; font-size: 11px; background: var(--card-background-color, #fff);
                 color: var(--primary-text-color); box-shadow: 0 1px 4px rgba(0,0,0,.25); pointer-events: none; }
  .map .legend span { display: inline-flex; align-items: center; gap: 4px; }
  .map .legend i { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
`;

const STYLE = CARD_STYLE + MAP_STYLE;

function distanceText(hass, l, km) {
  if (km == null) return "";
  if (Number(km) === 0) return t(l, "inside");
  return Number(km) < 1 ? `${formatNumber(hass, Number(km) * 1000, 0)} m` : `${formatNumber(hass, km, 1)} km`;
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

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _device() {
    return this._config?.device_id || findLocations(this._hass)[0];
  }
}

class FiAirspaceCard extends BaseCard {
  static defaults = { show_map: true, show_list: true, list_count: 20, map_aspect_ratio: "16:9", map_theme: "auto", legend: true };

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
    this._map?.select(this._selected);
    this._renderList();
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
    this._data = data;
    const title = this._config.title || t(l, "title");
    this.shadowRoot.getElementById("top").innerHTML = `
      <div class="header"><div class="title">${esc(title)}</div>${chip(l, data.status)}</div>
      <div class="sub reason">${esc(data.reason || t(l, `${data.status}_long`))}</div>`;
    this.shadowRoot.querySelector(".chip").addEventListener("click", () => moreInfo(this, ents.status));
    if (this._selected && !data.zones.some((z) => z.id === this._selected)) this._selected = null;
    this._updateMap(l, data);
    this._renderList();
  }

  _updateMap(l, data) {
    const holder = this.shadowRoot.getElementById("map");
    const show = this._config.show_map && Number.isFinite(data.lat) && Number.isFinite(data.lon);
    holder.hidden = !show;
    if (!show) return;
    const [rw, rh] = String(this._config.map_aspect_ratio || "16:9").split(":").map(Number);
    holder.style.aspectRatio = `${rw || 16} / ${rh || 9}`;
    if (!this._map) this._map = new AirspaceMap(holder, this);
    const theme = this._config.map_theme;
    const dark = theme === "dark" || (theme !== "light" && Boolean(this._hass.themes?.darkMode));
    this._map.selected = this._selected;
    const key = [data.lat, data.lon, data.radius, data.updated, data.features.map((f) => `${f.id}:${f.properties.active}`).join(",")].join("|");
    this._map.update(
      { ...data, key },
      { key: [dark, l, this._config.tile_url, this._config.map_zoom, this._config.legend].join("|"), dark, zoom: this._config.map_zoom,
        tile_url: this._config.tile_url, legend: this._config.legend, text: STRINGS[l] },
    );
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
    rest.innerHTML = `<div class="list">${rows || `<div class="empty">${esc(t(l, "none"))}</div>`}</div>
      <div class="footer">${esc(t(l, "items", { n: this._data.zones.length }))} · ${esc(t(l, "disclaimer"))}</div>`;
    rest.querySelectorAll(".row").forEach((row) => row.addEventListener("click", (ev) => {
      if (ev.target.closest("a")) return;
      this._select(row.dataset.zone);
    }));
  }

  disconnectedCallback() {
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
  .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 12px; }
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
      { name: "map_aspect_ratio", selector: { select: { mode: "dropdown", options: ["16:9", "4:3", "1:1", "2:1"] } } },
      { name: "map_theme", selector: { select: { mode: "dropdown", options: ["auto", "light", "dark"] } } },
      { name: "map_zoom", selector: { number: { min: MIN_ZOOM, max: MAX_ZOOM, mode: "box" } } },
      { name: "tile_url", selector: { text: {} } },
    ],
    status: [
      { name: "device_id", selector: { device: { integration: DOMAIN } } },
      { name: "title", selector: { text: {} } },
      { name: "show_stats", selector: { boolean: {} } },
    ],
  };

  static labels = {
    en: { device_id: "Location", title: "Title", show_map: "Show map", legend: "Show legend", show_list: "Show list", list_count: "Areas in the list", map_aspect_ratio: "Map shape", map_theme: "Map style", map_zoom: "Map zoom (empty = fit the radius)", tile_url: "Own map tiles URL (optional)", show_stats: "Show nearest restriction and counts" },
    fi: { device_id: "Sijainti", title: "Otsikko", show_map: "Näytä kartta", legend: "Näytä selite", show_list: "Näytä lista", list_count: "Alueita listassa", map_aspect_ratio: "Kartan muoto", map_theme: "Kartan tyyli", map_zoom: "Kartan zoomaus (tyhjä = säde mahtuu)", tile_url: "Oma karttapalvelin (valinnainen)", show_stats: "Näytä lähin rajoitus ja määrät" },
    sv: { device_id: "Plats", title: "Rubrik", show_map: "Visa karta", legend: "Visa teckenförklaring", show_list: "Visa lista", list_count: "Områden i listan", map_aspect_ratio: "Kartans form", map_theme: "Kartstil", map_zoom: "Kartans zoom (tomt = radien ryms)", tile_url: "Egen kartserver (valfri)", show_stats: "Visa närmaste begränsning och antal" },
  };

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
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => FiAirspaceCardEditor.labels[l]?.[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    const defaults = kind === "map" ? FiAirspaceCard.defaults : FiAirspaceStatusCard.defaults;
    this._form.hass = this._hass;
    this._form.schema = FiAirspaceCardEditor.schemas[kind];
    this._form.data = { ...defaults, ...this._config };
  }
}

if (!customElements.get("fi-airspace-card")) {
  customElements.define("fi-airspace-card", FiAirspaceCard);
  customElements.define("fi-airspace-status-card", FiAirspaceStatusCard);
  customElements.define("fi-airspace-card-editor", FiAirspaceCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push(
    {
      type: "fi-airspace-card",
      name: "Suomen ilmatila: kartta / airspace map",
      description: "Drone zones and NOTAM restrictions on a map, a list by distance and each area's details.",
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
}
