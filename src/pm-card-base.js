// pm-card-base.js
// - show_title: Kartentitel separat ein-/ausblendbar
// - icon_colors: pro-Icon-Farbe aus Config verwenden
// - FIX: Header-Title sicher quoten (")
import { t } from "./pm-i18n.js";

const ICONS = {
  moisture: "mdi:water-percent",
  temp: "mdi:thermometer",
  light: "mdi:white-balance-sunny",
  conduct: "mdi:leaf",
  battery: "mdi:battery",
};
export const VALUES = Object.keys(ICONS);
const UNITS = { moisture: "%", temp: "°C", light: "mmol/m²", conduct: "µS/cm", battery: "%" };

if (!window.__PM_PLANT_BASE_LOGGED) {
  window.__PM_PLANT_BASE_LOGGED = true;
  // eslint-disable-next-line no-console
  console.info("%cpm-plant-card base " + __VERSION__, "color:#0b93ff;font-weight:700");
}

function fmt(hass, v, frac = 0) {
  const n = Number(v);
  if (!Number.isFinite(n)) return null;
  const loc = hass?.locale?.language || navigator.language || "en-US";
  try { return new Intl.NumberFormat(loc, { maximumFractionDigits: frac }).format(n); }
  catch { return String(n); }
}
function unitOf(hass, eid, fb) {
  return hass?.states?.[eid]?.attributes?.unit_of_measurement ?? fb ?? "";
}
function deriveFromBase(hass, base) {
  if (!base) return {};
  const SUF = {
    moisture: ["_moisture", "_soil_moisture", "_feuchte"],
    temp: ["_temp", "_temperature"],
    light: ["_light", "_illuminance", "_lux"],
    conduct: ["_conduct", "_conductivity", "_ec"],
    battery: ["_battery", "_batt", "_akku"],
  };
  let prefix = base;
  for (const arr of Object.values(SUF)) {
    for (const s of arr) {
      if (base.endsWith(s)) { prefix = base.slice(0, -s.length); break; }
    }
  }
  const out = {};
  for (const [k, arr] of Object.entries(SUF)) {
    for (const sfx of arr) {
      const id = `${prefix}${sfx}`;
      if (hass?.states?.[id]) { out[k] = id; break; }
    }
  }
  if (!out.moisture && hass?.states?.[base]) out.moisture = base;
  return out;
}

// Chevron-Level aus Entity-Attributen lesen (chevron_level: -2..2)
function chevronInfo(hass, eid) {
  const lvl = Number(hass?.states?.[eid]?.attributes?.chevron_level);
  if (!Number.isFinite(lvl) || lvl === 0) return null;
  const dir = lvl > 0 ? "up" : "down";
  const abs = Math.min(2, Math.abs(lvl));
  const icon =
    abs === 2
      ? (dir === "up" ? "mdi:chevron-double-up" : "mdi:chevron-double-down")
      : (dir === "up" ? "mdi:chevron-up" : "mdi:chevron-down");
  return { dir, level: abs, icon };
}

// "today", "3 days ago": whole calendar days, that is what counts for watering
function daysAgo(hass, iso) {
  const day = (d) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5;
  const days = day(new Date(iso)) - day(new Date());
  return new Intl.RelativeTimeFormat(hass?.locale?.language || "en", { numeric: "auto" }).format(days, "day");
}
function shortDate(hass, iso) {
  return new Date(iso).toLocaleString(hass?.locale?.language || "en", { day: "numeric", month: "numeric", year: "numeric", hour: "numeric", minute: "2-digit" });
}

// Exact days only as far as the forecast is reliable
function forecast(days) {
  if (days <= 1) return t(days < 1 ? "water_today" : "water_tomorrow");
  if (days <= 3) return t("water_days", { count: days });
  return t(days <= 7 ? "water_week" : "water_later");
}

// Critical values first, then plants without data, then warnings. Within these the most important value decides,
// further problems only count if it is the same: a critically dry plant is always above one that only lacks light.
const IMPORTANCE = ["moisture", "temp", "conduct", "light", "battery"];
function problems(hass, ids, shown) {
  const found = { 1: [], 2: [] };
  for (const key of IMPORTANCE.filter((k) => shown.includes(k))) {
    const level = Number(hass.states[ids[key]]?.attributes?.chevron_level) || 0;
    if (level) found[Math.min(2, Math.abs(level))].push({ key, dir: level < 0 ? "low" : "high" });
  }
  return found;
}
function urgency(found, silent) {
  if (silent) return 48; // more than all warnings (31), less than any critical value (64)
  const sum = (list) => list.reduce((n, { key }) => n + (16 >> IMPORTANCE.indexOf(key)), 0);
  return sum(found[2]) * 64 + sum(found[1]);
}

// All plants of a hub (config entry of the integration) or of a room (area of the plant device, in any hub),
// so new plants show up on their own.
// "order" holds device IDs, they stay the same when a plant is renamed. All others follow by name.
export function plantsOf(hass, { hub, area, order = [] }) {
  const place = (id) => { const i = order.indexOf(id); return i < 0 ? order.length : i; };
  const belongs = hub ? (d) => d.config_entry_id === hub : (d) => d.area_id === area;
  const devices = new Map(
    Object.values(hass.devices || {}).filter(belongs).map((d) => [d.id, { ids: {}, device: d }])
  );
  for (const e of Object.values(hass.entities || {})) {
    // The integration sets the translation key to the metric: moisture, temp, light, conduct, battery
    if (e.platform === "plant_manager" && ICONS[e.translation_key]) {
      const plant = devices.get(e.device_id);
      if (plant) plant.ids[e.translation_key] = e.entity_id;
    }
  }
  return [...devices.values()]
    .filter(({ ids }) => Object.keys(ids).length)
    .map(({ ids, device }) => ({
      ...ids,
      id: device.id,
      name: device.name_by_user || device.name,
      area: hass.areas?.[device.area_id]?.name,
    }))
    .sort((a, b) => place(a.id) - place(b.id) || a.name.localeCompare(b.name, hass.locale?.language, { numeric: true }));
}

const HTML_CHARS = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => HTML_CHARS[c]);
// Quotes, brackets, spaces and backslashes would end the url('…') in the style.
const cssUrl = (v) => String(v).replace(/["'()\\\s]/g, (c) => `%${c.charCodeAt(0).toString(16).padStart(2, "0")}`);

// A picture uploaded in the integration always wins, so replacing it there is enough.
// Otherwise the picture set in the card, then the one of the plant.
function pictureOf(plant, fromPlant) {
  if (fromPlant?.startsWith("/api/image/serve/")) return fromPlant;
  return plant.image || (fromPlant || "").replace(/^\/config\/www\//, "/local/");
}

export class PMPlantCard extends HTMLElement {
  static getConfigElement() { return document.createElement("pm-plant-card-editor"); }
  static getStubConfig(hass) {
    const plant = Object.values(hass?.entities || {}).find((e) => e.platform === "plant_manager");
    const hub = hass?.devices?.[plant?.device_id]?.config_entry_id;
    return {
      title: "Plants",
      show_title: true,
      show_header: true,
      show_images: true,
      hide_empty: true,
      show_location: true,
      show_species: true,
      icon_colors: {},
      ...(hub ? { hub, plants: [] } : { plants: [{ entity: "" }] }),
    };
  }

  constructor() { super(); this._config = undefined; this._hass = undefined; }

  setConfig(cfg) {
    this._config = {
      title: cfg?.title ?? "Plants",
      show_title: cfg?.show_title !== false,
      show_header: cfg?.show_header !== false,
      show_images: cfg?.show_images !== false,
      hide_empty: !!cfg?.hide_empty,
      show_location: cfg?.show_location !== false,
      show_species: !!cfg?.show_species,
      show_watered: !!cfg?.show_watered,
      show_forecast: !!cfg?.show_forecast,
      sort_urgent: !!cfg?.sort_urgent,
      show_arrows: cfg?.show_arrows !== false,
      show_reasons: !!cfg?.show_reasons,
      hide_values: cfg?.hide_values || [],
      light_as: cfg?.light_as === "lux" ? "lux" : "amount",
      icon_colors: cfg?.icon_colors || {},
      hub: cfg?.hub || "",
      area: cfg?.area || "",
      order: cfg?.order || [],
      hidden: cfg?.hidden || [],
      names: cfg?.names || {},
      plants: Array.isArray(cfg?.plants) ? cfg.plants : [],
    };
    this._cache = undefined;
    this._render();
  }
  set hass(hass) { this._hass = hass; this._render(); }
  getCardSize() { return Math.max(1, (this._plants().length || 1)); }

  // Plants to show: those of the hub or room, or the ones selected one by one
  _plants() {
    const { hub, area, plants, order, hidden, names } = this._config || {};
    if (!(hub || area) || !this._hass) return plants || [];
    const { entities, devices, areas } = this._hass;
    const c = this._cache;
    if (!c || c.entities !== entities || c.devices !== devices || c.areas !== areas) {
      const all = plantsOf(this._hass, { hub, area, order });
      this._cache = { entities, devices, areas, any: all.length > 0, plants: all.filter((p) => !hidden.includes(p.id)).map((p) => ({ ...p, name: names[p.id] || p.name })) };
    }
    return this._cache.plants;
  }

  _iconColor(key) {
    return esc((this._config.icon_colors && this._config.icon_colors[key]) || "var(--primary-color)");
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

    const shown = VALUES.filter((k) => !this._config.hide_values.includes(k));
    const icons = shown.map((k) => `<div class="ico"><ha-icon style="color:${this._iconColor(k)}" icon="${ICONS[k]}"></ha-icon></div>`).join("");
    const rows = [];
    const plants = this._plants().map((p) => {
      const base = (p.entity || "").trim();
      const auto = deriveFromBase(this._hass, base);
      const ids = {
        moisture: p.moisture || auto.moisture,
        temp:     p.temp     || auto.temp,
        light:    p.light    || auto.light,
        conduct:  p.conduct  || auto.conduct,
        battery:  p.battery  || auto.battery,
      };
      const known = Object.values(ids).filter(Boolean);
      const noData = known.map((id) => this._hass.states[id]?.attributes?.no_data_since).find(Boolean);
      const found = problems(this._hass, ids, shown);
      return { p, base, ids, known, noData, found, urgency: urgency(found, noData) };
    });
    // The sort is stable: equally urgent plants keep the order of the card
    if (this._config.sort_urgent) plants.sort((a, b) => b.urgency - a.urgency);
    for (const { p, base, ids, known, noData, found } of plants) {
      if (this._config.hide_empty && known.length === 0) continue;

      const firstE = known.find(e => !!e);
      const stFirst = firstE ? this._hass.states[firstE] : undefined;

      const name = p.name || (base ? base.split(".").pop() : t("plant"));
      const img  = pictureOf(p, known.map((e) => this._hass.states[e]?.attributes?.image_path).find(Boolean));
      const loc  = p.location || (this._config.hub && (stFirst?.attributes?.location_note || p.area))
        || (this._config.area && stFirst?.attributes?.location_note) || "";
      const species = p.species || stFirst?.attributes?.species || "";

      const mkCell = (eid, unitFallback, frac = 0) => {
        const st = eid && this._hass.states[eid];
        let num = st ? fmt(this._hass, st.state, frac) : null;
        let unit = eid ? unitOf(this._hass, eid, unitFallback) : unitFallback;
        let tip = "";
        // Light is judged by the amount per day. The whole card shows either this amount or the current value,
        // never both units side by side. Sensors of other integrations have no amount and stay as they are.
        const { light_sum: sum, light_days: days, light_peak: peak, limits, chevron_level: level } = st?.attributes || {};
        if (st?.attributes.device_class === "illuminance" && level !== undefined) {
          const lux = this._config.light_as === "lux";
          const amount = fmt(this._hass, sum ?? NaN);
          if (!amount) {
            tip = t("light_tip_wait") + (num && !lux ? ` (${num} ${unit})` : "");
          } else if (level > 0) {
            tip = t("light_tip_high", { value: fmt(this._hass, peak), limit: fmt(this._hass, limits?.high1 ?? limits?.high2) });
          } else {
            const limit = fmt(this._hass, limits?.low1 ?? limits?.low2 ?? NaN);
            tip = t(limit ? "light_tip" : "light_tip_ok", { value: amount, limit, days });
          }
          if (!lux) {
            num = amount;
            unit = UNITS.light;
          } else if (amount) {
            tip = `${t("light_tip_lux")} ${tip}`;
          }
        }
        return `
          <div class="val" data-entity="${esc(eid)}" ${tip ? `title="${esc(tip)}"` : ""}>
            <div class="num">${esc(num ?? "—")}</div>
            <div class="unit">${esc(unit)}</div>
          </div>`;
      };

      const mkChev = (eid) => {
        const info = eid && chevronInfo(this._hass, eid);
        if (!info) return `<div class="chev-cell"></div>`;
        const lvlCls = info.level === 2 ? "chev--lvl2" : "chev--lvl1";
        const dirCls = info.dir === "up" ? "chev--up" : "chev--down";
        return `<div class="chev-cell"><ha-icon class="chev ${lvlCls} ${dirCls}" icon="${esc(info.icon)}"></ha-icon></div>`;
      };

      const watered = this._config.show_watered && this._hass.states[ids.moisture]?.attributes?.last_watered;
      const soil = this._hass.states[ids.moisture]?.attributes;
      const dryIn = soil?.water_in_days;
      // Too dry is already named among the warnings as text
      const dry = Number(soil?.chevron_level) < 0 && !(this._config.show_reasons && shown.includes("moisture"));
      const next = this._config.show_forecast && !noData && (dry ? t("water_now") : dryIn != null && forecast(dryIn));
      const nextTip = dry ? "" : t("water_tip", { limit: fmt(this._hass, soil?.limits?.low1 ?? soil?.limits?.low2) });
      // The arrows in words
      const reason = (level, cls, icon, text) => this._config.show_reasons && !noData && found[level].length > 0
        && `<div class="note ${cls}"><ha-icon icon="${icon}"></ha-icon><span>${esc(t(text, { list: found[level].map(({ key, dir }) => t(`why_${key}_${dir}`)).join(", ") }))}</span></div>`;
      const notes = [
        reason(2, "note--critical", "mdi:alert-circle-outline", "reason_critical"),
        reason(1, "note--warning", "mdi:alert-outline", "reason_warning"),
        noData && `<div class="note note--silent"><ha-icon icon="mdi:access-point-off"></ha-icon>${esc(t("no_data_since", { when: shortDate(this._hass, noData) }))}</div>`,
        next && `<div class="note" ${nextTip ? `title="${esc(nextTip)}"` : ""}><ha-icon icon="mdi:calendar-clock"></ha-icon>${esc(next)}</div>`,
        watered && `<div class="note" title="${esc(shortDate(this._hass, watered))}"><ha-icon icon="mdi:watering-can-outline"></ha-icon>${esc(t("watered", { when: daysAgo(this._hass, watered) }))}</div>`,
      ].filter(Boolean).join("");

      rows.push(`
        <div class="plant">
          <div class="title-row">
            <div class="title-block">
              <div class="name">${esc(name)}</div>
              ${this._config.show_species && species ? `<div class="species">${esc(species)}</div>` : ``}
            </div>
            ${this._config.show_location && loc ? `<div class="loc">${esc(loc)}</div>` : ``}
          </div>
          <div class="row2 ${this._config.show_images !== false ? "with-thumb" : "no-thumb"}">
            ${this._config.show_images !== false ? `<div class="thumb ${img ? "" : "thumb--empty"}" ${img ? `style="background-image:url('${esc(cssUrl(img))}')" data-image="${esc(img)}"` : ""}></div>` : ``}
            <div class="metrics">
              <div class="icons5">${icons}</div>
              <div class="vals5">${shown.map((k) => mkCell(ids[k], k === "light" && this._config.light_as === "lux" ? "lx" : UNITS[k], k === "temp" ? 1 : 0)).join("")}</div>
              ${this._config.show_arrows ? `<div class="chevs5">${shown.map((k) => mkChev(ids[k])).join("")}</div>` : ""}
            </div>
          </div>
          ${notes ? `<div class="notes">${notes}</div>` : ""}
        </div>`);
    }

    const style = `
      <style>
        :host { --thumb-size: 84px; --values: ${shown.length || 1}; }
        .wrap { padding: 6px 10px 10px; color: var(--primary-text-color); }
        .hdr5 { display:grid; grid-template-columns: repeat(var(--values), minmax(0,1fr)); gap:0 8px; text-align:center; font-weight:600; opacity:.85; margin-bottom:2px;
          /* narrow cards: smaller instead of overlapping, about nine characters fit per column */
          font-size: min(1em, calc(15.5cqw / var(--values))); }
        .hdr5 > div { overflow:hidden; text-overflow:ellipsis; }
        .hdr-box { container-type: inline-size; }
        .icons5 { display:grid; grid-template-columns: repeat(var(--values), minmax(0,1fr)); gap:2px 8px; text-align:center; }
        .icons5 ha-icon { --mdc-icon-size:22px; } /* Farbe pro Icon inline */
        .empty { padding:8px 0; color: var(--secondary-text-color); }
        .plant { padding:8px 0; border-bottom:1px solid var(--divider-color,#e0e0e0); }
        .plant:last-child { border-bottom:0; }
        .title-row { display:flex; align-items:flex-start; gap:8px; margin-bottom:4px; }
        .title-block { display:flex; flex-direction:column; gap:2px; }
        .title-row .name { font-weight:600; }
        .species { font-size:.9em; color: var(--secondary-text-color); opacity:.9; }
        .title-row .loc { margin-left:auto; text-align:end; font-size:.9em; color: var(--secondary-text-color); opacity:.9; }
        .row2.with-thumb { display:grid; grid-template-columns: var(--thumb-size) 1fr; gap: 8px; align-items: stretch; }
        .row2.no-thumb { display:block; }
        .thumb { width: var(--thumb-size); height: var(--thumb-size); border-radius: 8px; background-size: cover; background-position: center; background-color: transparent; }
        .thumb.thumb--empty { background: none; }
        .vals5 { display:grid; grid-template-columns: repeat(var(--values), minmax(0,1fr)); gap:2px 8px; text-align:center; }
        .val { display:flex; flex-direction:column; align-items:center; gap:2px; cursor: pointer; }
        .val .num { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
        .val .unit { font-size:.85em; color: var(--secondary-text-color); opacity:.9; line-height:1; white-space:nowrap; }

        /* Chevron-Zeile */
        .chevs5 { display:grid; grid-template-columns: repeat(var(--values), minmax(0,1fr)); gap:0 8px; text-align:center; margin-top:1px; }
        .chev-cell { min-height: 18px; display:flex; align-items:center; justify-content:center; }
        .chev { --mdc-icon-size:18px; }
        .notes { display:flex; flex-wrap:wrap; gap:2px 16px; margin-top:4px; font-size:.9em; color: var(--secondary-text-color); }
        .note { display:flex; align-items:center; gap:4px; --mdc-icon-size:16px; }
        .note ha-icon { flex: none; }
        .note--silent, .note--critical { color: var(--error-color, #ff5252); }
        .note--warning { color: var(--warning-color, #ffa000); }
        .chev--lvl1 { color: var(--warning-color, #ffa000); }
        .chev--lvl2 { color: var(--error-color, #ff5252); }
      </style>`;

    const headerBlock = this._config.show_header !== false ? `
      <div class="hdr-box"><div class="hdr5">${shown.map((k) => `<div>${esc(t(`hdr_${k}`))}</div>`).join("")}</div></div>
      <div class="icons5" style="margin-bottom:4px;">${icons}</div>` : ``;

    const headerAttr = (this._config.show_title !== false) ? `header="${esc(this._config.title || "Plants")}"` : ``;

    this.shadowRoot.innerHTML = `
      ${style}
      <ha-card ${headerAttr}>
        <div class="wrap" id="wrap">
          ${headerBlock}
          ${rows.join("") || (this._config.hub || this._config.area ? `<div class="empty">${esc(t(this._cache?.any ? "all_hidden" : "no_plants"))}</div>` : "")}
        </div>
      </ha-card>`;

    this.shadowRoot.getElementById("wrap")?.addEventListener("click", (ev) => {
      const el = ev.composedPath().find((n) => n?.classList?.contains?.("val"));
      if (!el) return;
      const eid = el.getAttribute("data-entity");
      if (!eid) return;
      this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: eid } }));
    }, { passive: true });
  }
}
