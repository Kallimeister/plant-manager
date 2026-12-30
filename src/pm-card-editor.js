// pm-card-editor.js – Debounce für name/location/image; Show-title/Collapse/Reorder bleiben
import { t } from "./pm-i18n.js";
import { plantsOf, VALUES } from "./pm-card-base.js";

const DEFAULT_CFG = {
  title: "Plants",
  show_title: true,
  show_header: true,
  show_images: true,
  hide_empty: true,
  show_location: true,
  show_species: false,
  show_watered: false,
  show_forecast: false,
  show_arrows: true,
  show_reasons: false,
  sort_urgent: false,
  icon_colors: {},
  plants: [],
};

if (!window.__PM_PLANT_EDITOR_LOGGED) {
  window.__PM_PLANT_EDITOR_LOGGED = true;
  // eslint-disable-next-line no-console
  console.info("%cpm-plant-card editor " + __VERSION__, "color:#0b93ff;font-weight:700");
}

// Filled in when "customize colors" is switched on. The battery keeps the color of the theme.
const SUGGESTED_COLORS = { moisture: "#4a5cff", temp: "#fb0000", light: "#e3bd37", conduct: "#10b618" };

// Native buttons: mwc-button, mwc-icon-button and ha-textfield are gone in current Home Assistant
function actionButton(icon, label, name, disabled, action) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "icon-btn";
  btn.dataset.tip = label;
  btn.setAttribute("aria-label", `${label}: ${name}`);
  btn.disabled = disabled;
  const i = document.createElement("ha-icon"); i.icon = icon; btn.append(i);
  btn.addEventListener("click", action);
  return btn;
}
// Both lists: to the top, up, down, to the bottom
function moveButtons(idx, total, name, move) {
  const last = total - 1;
  return [
    actionButton("mdi:chevron-double-up", t("move_top"), name, idx === 0, () => move(idx, 0)),
    actionButton("mdi:chevron-up", t("move_up"), name, idx === 0, () => move(idx, idx - 1)),
    actionButton("mdi:chevron-down", t("move_down"), name, idx === last, () => move(idx, idx + 1)),
    actionButton("mdi:chevron-double-down", t("move_bottom"), name, idx === last, () => move(idx, last)),
  ];
}
function moved(list, from, to) {
  const result = [...list];
  result.splice(to, 0, ...result.splice(from, 1));
  return result;
}

export class PMPlantCardEditor extends HTMLElement {
  constructor() {
    super();
    this._config = { ...DEFAULT_CFG };
    this._hass = undefined;
    this.__hassProxy = undefined;

    this._entityRegistry = null;
    this._deviceRegistry = null;
    this._areaRegistry   = null;

    this._collapsedA = [];
    this._typingTimers = Object.create(null); // Debounce pro Pflanzenblock
  }

  setConfig(config) {
    // Home Assistant hands every change back. Rendering again would swallow the click that ended typing
    if (this._emitted && JSON.stringify(config) === this._emitted) return;
    this._config = {
      ...config, // also what Home Assistant keeps in the card, such as layout and visibility
      title: config?.title ?? "Plants",
      show_title: config?.show_title !== false,
      show_header: config?.show_header !== false,
      show_images: config?.show_images !== false,
      hide_empty: !!config?.hide_empty,
      show_location: config?.show_location !== false,
      show_species: !!config?.show_species,
      show_watered: !!config?.show_watered,
      show_forecast: !!config?.show_forecast,
      show_arrows: config?.show_arrows !== false,
      show_reasons: !!config?.show_reasons,
      sort_urgent: !!config?.sort_urgent,
      hide_values: config?.hide_values || [],
      light_as: config?.light_as === "lux" ? "lux" : "amount",
      icon_colors: config?.icon_colors || {},
      hub: config?.hub || "",
      area: config?.area || "",
      order: config?.order || [],
      hidden: config?.hidden || [],
      names: config?.names || {},
      plants: Array.isArray(config?.plants) ? config.plants.map((p) => ({ ...p })) : [],
    };
    if (this._config.hub || this._config.area) this._source = this._config.hub ? "hub" : "area";
    if (Object.keys(this._config.icon_colors).length) this._colors = true;
    const len = this._config.plants.length;
    const prev = this._collapsedA || [];
    // On editor open: existing plants start collapsed (true); preserve state across re-renders.
    this._collapsedA = Array.from({ length: len }, (_, i) =>
      i < prev.length ? !!prev[i] : true
    );
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first && this.shadowRoot) this._render(); // the plants of a hub or room need hass
  }

  _emit() {
    const { hub, area, order, hidden, names, hide_values, light_as, ...rest } = this._config;
    const cfg = {
      type: "custom:pm-plant-card", ...rest,
      ...(hub && { hub }), ...(area && { area }), ...(order.length && { order }), ...(hidden.length && { hidden }),
      ...(hide_values.length && { hide_values }), ...(light_as === "lux" && { light_as }),
      ...(Object.keys(names).length && { names }),
    };
    this._emitted = JSON.stringify(cfg);
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: cfg } }));
  }

  /* ---------- Helpers ---------- */
  _makeHassProxy() {
    const base = this._hass;
    if (!base) return undefined;
    if (this.__hassProxy && this.__hassProxy.__base === base) return this.__hassProxy;

    const prox = Object.create(base);
    prox.__base = base;
    // Workaround für “term”-Param im Picker
    prox.localize = (key, ...args) => {
      if (
        key === "ui.components.entity.entity-picker.no_match" ||
        key === "ui.components.device-picker.no_match"
      ) {
        const hasTerm = args.length % 2 === 0 && args.some((v, i) => i % 2 === 0 && v === "term");
        return base.localize(key, ...(hasTerm ? args : [...args, "term", ""]));
      }
      return base.localize(key, ...args);
    };
    this.__hassProxy = prox;
    return prox;
  }

  async _ensureRegistries() {
    if (!this._hass?.connection) return;
    if (!this._entityRegistry) {
      this._entityRegistry = await this._hass.connection.sendMessagePromise({ type: "config/entity_registry/list" });
    }
    if (!this._deviceRegistry) {
      this._deviceRegistry = await this._hass.connection.sendMessagePromise({ type: "config/device_registry/list" });
    }
    if (!this._areaRegistry) {
      this._areaRegistry   = await this._hass.connection.sendMessagePromise({ type: "config/area_registry/list" });
    }
  }

  _pickBy(predicates, states, exclude = new Set()) {
    // Try each predicate in order (most specific first); skip already-claimed entities.
    for (const fn of predicates) {
      const hit = states.find((s) => {
        if (exclude.has(s.entity_id)) return false;
        try { return fn(s); } catch { return false; }
      });
      if (hit) return hit.entity_id;
    }
    return undefined;
  }

  async _autoMapFromDevice(device_id, plantPrev) {
    await this._ensureRegistries();
    const er = this._entityRegistry || [];
    const dr = this._deviceRegistry || [];
    const ar = this._areaRegistry  || [];

    const device = dr.find((d) => d.id === device_id);
    const areaId = device?.area_id;
    const area = ar.find((a) => a.area_id === areaId);
    const areaName = area?.name || "";

    const eids = er.filter((e) => e.device_id === device_id).map((e) => e.entity_id);
    const states = eids.map((id) => this._hass.states[id]).filter(Boolean);

    const firstWith = (key) => states.find((s) => s?.attributes && s.attributes[key] != null);
    const attrLocation = firstWith("location_note")?.attributes?.location_note;

    const byDC   = (...dc) => (s) => dc.includes(String(s.attributes.device_class || "").toLowerCase());
    const byUnit = (...u)  => (s) => u.includes(String(s.attributes.unit_of_measurement || "").toLowerCase());
    const byName = (...n)  => (s) => {
      const id = s.entity_id.toLowerCase();
      const name = String(s.attributes.friendly_name || "").toLowerCase();
      return n.some((x) => id.includes(x) || name.includes(x));
    };

    // Pick in priority order, each step excluding already-claimed entity_ids.
    // This prevents battery (also %) from being grabbed as moisture, etc.
    const claimed = new Set();
    const pick = (cands) => {
      const id = this._pickBy(cands, states, claimed);
      if (id) claimed.add(id);
      return id;
    };

    // Order matters: most-distinctive first so unambiguous picks run before fuzzy ones.
    const battery  = pick([byDC("battery"),                        byName("batt","akku","battery")]);
    const temp     = pick([byDC("temperature"),                    byUnit("°c","c"),   byName("temp","temperatur")]);
    const light    = pick([byDC("illuminance","light"),            byUnit("lx","lux"), byName("illu","lux","light","hellig","helligkeit","illum")]);
    const conduct  = pick([byName("conduct","leit","ec","cond","conductivity")]);
    const moisture = pick([byDC("moisture","humidity"), byUnit("%"),                   byName("moist","soil","boden","feucht")]);

    const deviceName = device?.name_by_user || device?.name || device?.model || plantPrev?.name || "Plant";

    let merged = {
      ...plantPrev,
      device_id,
      moisture, temp, light, conduct, battery,
    };

    if (!merged.name)     merged.name = deviceName;
    if (!merged.location) merged.location = attrLocation || areaName || "";

    return merged;
  }

  /* ---------- Reorder ---------- */
  _movePlant(from, to) {
    this._config = { ...this._config, plants: moved(this._config.plants, from, to) };
    this._collapsedA = moved(this._collapsedA, from, to);
    this._emit();
    this._render();
  }

  // Plants of the hub or room: order and visibility only apply to this card
  _hubPlants() {
    const { hub, area } = this._config;
    return (hub || area) && this._hass ? plantsOf(this._hass, this._config) : [];
  }
  _change(values) {
    this._config = { ...this._config, ...values };
    this._emit();
    this._render();
  }
  _moveHubPlant(from, to) {
    this._change({ order: moved(this._hubPlants().map((p) => p.id), from, to) });
  }
  _toggleHubPlant(id) {
    const { hidden } = this._config;
    this._change({ hidden: hidden.includes(id) ? hidden.filter((x) => x !== id) : [...hidden, id] });
  }
  // Only for this card. Without rendering, otherwise a click on a button of the list gets lost
  _renameHubPlant(id, name) {
    const { [id]: _, ...names } = this._config.names;
    this._config = { ...this._config, names: name ? { ...names, [id]: name } : names };
    this._emit();
  }
  _hubList() {
    const plants = this._hubPlants();
    return plants.map((plant, idx) => {
      const hidden = this._config.hidden.includes(plant.id);
      const row = document.createElement("div");
      row.className = `hub-row${hidden ? " is-hidden" : ""}`;
      const name = document.createElement("input");
      name.value = this._config.names[plant.id] || "";
      name.placeholder = plant.name;
      name.dataset.tip = t("own_name");
      name.setAttribute("aria-label", `${t("own_name")}: ${plant.name}`);
      name.addEventListener("change", () => this._renameHubPlant(plant.id, name.value.trim()));
      row.append(
        name,
        actionButton(hidden ? "mdi:eye-off-outline" : "mdi:eye-outline", t(hidden ? "show_plant" : "hide_plant"), plant.name, false, () => this._toggleHubPlant(plant.id)),
        ...moveButtons(idx, plants.length, plant.name, (from, to) => this._moveHubPlant(from, to)),
      );
      return row;
    });
  }

  /* ---------- Colors ---------- */
  _switchColors(on) {
    // Off means the color of the theme. Switched on for the first time the suggestions apply, later the own colors return.
    if (!on) this._keptColors = this._config.icon_colors;
    this._colors = on;
    this._change({ icon_colors: on ? this._keptColors || { ...SUGGESTED_COLORS } : {} });
  }
  // Any CSS color as #rrggbb, which the color input needs
  _hex(color) {
    const probe = document.createElement("span");
    probe.style.color = "var(--primary-color)";
    if (color) probe.style.color = color;
    // Not into the editor: Home Assistant sets the configuration before the editor is on the page, colors are empty there
    document.body.append(probe);
    const canvas = document.createElement("canvas").getContext("2d");
    canvas.fillStyle = getComputedStyle(probe).color;
    probe.remove();
    canvas.fillRect(0, 0, 1, 1);
    return `#${[...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3).map((v) => v.toString(16).padStart(2, "0")).join("")}`;
  }
  _colorRows() {
    return VALUES.map((key) => {
      const row = document.createElement("label");
      row.className = "tog-row";
      const span = document.createElement("span");
      span.textContent = t(`color_${key}`);
      const input = document.createElement("input");
      input.type = "color";
      input.value = this._hex(this._config.icon_colors[key]);
      // Not "input": every change renders the editor again and would close the color picker
      input.addEventListener("change", () => this._change({ icon_colors: { ...this._config.icon_colors, [key]: input.value } }));
      row.append(span, input);
      return row;
    });
  }

  /* ---------- Editor UI ---------- */
  _addPlant() {
    this._config = { ...this._config, plants: [...this._config.plants, { device_id: "" }] };
    this._collapsedA = [...this._collapsedA, false];  // new plant starts expanded
    this._emit();
    this._render();
  }
  _removePlant(i) {
    const arr = [...this._config.plants]; arr.splice(i, 1);
    const col = [...this._collapsedA]; col.splice(i, 1);
    this._config = { ...this._config, plants: arr };
    this._collapsedA = col;
    this._emit();
    this._render();
  }
  _toggleCollapsed(i) {
    const col = [...this._collapsedA];
    col[i] = !col[i];
    this._collapsedA = col;
    this._render();
  }
  _toggleAllCollapsed() {
    // If any are expanded → collapse all. If all collapsed → expand all.
    const anyExpanded = this._collapsedA.some((c) => !c);
    this._collapsedA = this._collapsedA.map(() => anyExpanded);
    this._render();
  }

  // Explains the icons when the pointer rests on them, with the tooltip of Home Assistant if it is loaded
  _addTooltips() {
    const own = customElements.get("ha-tooltip");
    this.shadowRoot.querySelectorAll("[data-tip]").forEach((el, i) => {
      if (!own) { el.title = el.dataset.tip; return; }
      el.id = `tip${i}`;
      const tip = document.createElement("ha-tooltip");
      tip.setAttribute("for", el.id);
      tip.textContent = el.dataset.tip;
      this.shadowRoot.append(tip);
    });
  }

  _plantSchema(collapsed = false) {
    if (collapsed) return [{ name: "device_id", selector: { device: {} } }];
    return [
      { name: "device_id", selector: { device: {} } },
      { name: "moisture", selector: { entity: { include_domains: ["sensor"] } } },
      { name: "temp",     selector: { entity: { include_domains: ["sensor"] } } },
      { name: "light",    selector: { entity: { include_domains: ["sensor"] } } },
      { name: "conduct",  selector: { entity: { include_domains: ["sensor"] } } },
      { name: "battery",  selector: { entity: { include_domains: ["sensor"] } } },
      { name: "name",     selector: { text: {} } },
      { name: "location", selector: { text: {} } },
      { name: "image",    selector: { text: {} } },
    ];
  }
  _plantLabel(schema) {
    const map = {
      device_id: t("lbl_device"),
      moisture:  t("lbl_moisture"),
      temp:      t("lbl_temp"),
      light:     t("lbl_light"),
      conduct:   t("lbl_conduct"),
      battery:   t("lbl_battery"),
      name:      t("meta_name"),
      location:  t("meta_location"),
      image:     t("meta_image"),
    };
    return map[schema.name] || schema.name;
  }

  _flushTyping(idx) {
    const key = `p${idx}`;
    if (this._typingTimers[key]) {
      clearTimeout(this._typingTimers[key]);
      delete this._typingTimers[key];
      this._emit();
    }
  }

  _plantBlock(idx, plant, total) {
    const prox = this._makeHassProxy();
    const collapsed = !!this._collapsedA[idx];

    const wrap = document.createElement("div");
    wrap.className = "plant-block";

    const head = document.createElement("div");
    head.className = "plant-head";

    const title = document.createElement("div");
    title.className = "plant-title";
    title.textContent = `${t("plant")} ${idx + 1}`;

    const ctrls = document.createElement("div");
    ctrls.className = "plant-ctrls";

    const name = plant.name || title.textContent;
    ctrls.append(
      actionButton(collapsed ? "mdi:eye-outline" : "mdi:eye-off-outline", t(collapsed ? "show_details" : "hide_details"), name, false, () => this._toggleCollapsed(idx)),
      ...moveButtons(idx, total, name, (from, to) => this._movePlant(from, to)),
      actionButton("mdi:trash-can-outline", t("remove"), name, false, () => this._removePlant(idx)),
    );
    head.append(title, ctrls);
    wrap.append(head);

    const form = document.createElement("ha-form");
    form.hass = prox;
    form.narrow = true;
    form.schema = this._plantSchema(collapsed);
    form.data = { ...plant };
    form.computeLabel = (s) => this._plantLabel(s);

    form.addEventListener("value-changed", async (e) => {
      let v = e.detail?.value || {};
      const prev = this._config.plants[idx] || {};
      const changed = Object.keys(v).filter((k) => v[k] !== prev[k]);
      if (changed.length === 0) return;

      // Gerätewechsel → sofort mit Auto-Mapping
      if (v.device_id && v.device_id !== prev.device_id) {
        v = await this._autoMapFromDevice(v.device_id, { ...prev, ...v });
        const plants = [...this._config.plants];
        plants[idx] = { ...plants[idx], ...v };
        this._config = { ...this._config, plants };
        this._emit();
        this._render(); // gefüllte Felder sofort anzeigen
        return;
      }

      // Änderungen lokal übernehmen
      const plants = [...this._config.plants];
      plants[idx] = { ...plants[idx], ...v };
      this._config = { ...this._config, plants };

      // Nur Textfelder? → Debounce, sonst sofort
      const TEXT_KEYS = new Set(["name", "location", "image"]);
      const onlyText = changed.every((k) => TEXT_KEYS.has(k));
      if (onlyText) {
        const key = `p${idx}`;
        if (this._typingTimers[key]) clearTimeout(this._typingTimers[key]);
        this._typingTimers[key] = setTimeout(() => this._flushTyping(idx), 600);
      } else {
        this._emit();
      }
    });

    // Commit bei Enter/Blur (auch wenn Debounce noch läuft)
    if (!form.__pm_commit_bindings) {
      form.__pm_commit_bindings = true;
      form.addEventListener("keydown", (ev) => { if (ev.key === "Enter") this._flushTyping(idx); }, true);
      form.addEventListener("focusout", () => this._flushTyping(idx), true);
    }

    wrap.append(form);
    return wrap;
  }

  _findScrollParent() {
    // Walk up the composed tree to find the nearest scrollable ancestor.
    let el = this;
    while (el) {
      const next = el.parentNode || el.host; // cross shadow boundaries
      if (!next) break;
      el = next;
      if (el.nodeType !== 1) continue;
      const { overflowY } = getComputedStyle(el);
      if ((overflowY === "auto" || overflowY === "scroll") && el.scrollHeight > el.clientHeight) {
        return el;
      }
    }
    return null;
  }

  _render() {
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const cfg = this._config || DEFAULT_CFG;

    // Preserve scroll position across full DOM rebuild.
    const scroller = this._findScrollParent();
    const scrollTop = scroller ? scroller.scrollTop : 0;

    // Build toggle rows: plain flex rows matching HA's native toggle style.
    const toggleDefs = [
      ["show_title",    t("show_title"),    cfg.show_title    !== false],
      ["show_header",   t("show_header"),   cfg.show_header   !== false],
      ["show_images",   t("show_images"),   cfg.show_images   !== false],
      ["hide_empty",    t("hide_empty"),    !!cfg.hide_empty           ],
      ["show_location", t("show_location"), cfg.show_location !== false],
      ["show_species",  t("show_species"),  !!cfg.show_species         ],
      ["show_forecast", t("show_forecast"), !!cfg.show_forecast        ],
      ["show_watered",  t("show_watered"),  !!cfg.show_watered         ],
      ["show_arrows",   t("show_arrows"),   cfg.show_arrows   !== false],
      ["show_reasons",  t("show_reasons"),  !!cfg.show_reasons         ],
      ["sort_urgent",   t("sort_urgent"),   !!cfg.sort_urgent          ],
      null,
      ...VALUES.map((k) => [k, t(`hdr_${k}`), !cfg.hide_values.includes(k)]),
      null,
      ["icon_colors",   t("icon_colors"),   !!this._colors             ],
    ];

    this.shadowRoot.innerHTML = `
      <style>
        .wrap  { padding: 10px 8px 12px; color: var(--primary-text-color); display:flex; flex-direction:column; gap:8px; }
        .btns  { display:flex; gap:6px; margin-top:2px; }
        .btn {
          font: inherit; font-weight: 500; padding: 8px 16px; border-radius: 18px; cursor: pointer;
          border: 1px solid var(--primary-color); background: none; color: var(--primary-color);
        }
        .btn--main { background: var(--primary-color); color: var(--text-primary-color, #fff); }
        .icon-btn {
          display: inline-flex; padding: 6px; border: 0; border-radius: 50%; background: none;
          color: var(--secondary-text-color); cursor: pointer;
        }
        .btn:hover, .icon-btn:hover:not(:disabled) { filter: brightness(0.9); background-color: var(--secondary-background-color); }
        .btn--main:hover { background-color: var(--primary-color); }
        .btn:focus-visible, .icon-btn:focus-visible { outline: 2px solid var(--primary-color); }
        .icon-btn:disabled { opacity: 0.35; cursor: default; }

        /* Toggle rows: match HA editor native look */
        .tog-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 4px;
          min-height: 40px;
          box-sizing: border-box;
          font-size: 1em;
          color: var(--primary-text-color);
        }
        .tog-row span { flex: 1; }
        .tog-head { margin-top: 6px; padding-top: 10px; border-top: 1px solid var(--divider-color, #e0e0e0); font-weight: 500; }
        .tog-head:empty { padding-top: 0; }

        input[type=color] { width: 48px; height: 28px; padding: 0; border: 1px solid var(--divider-color); border-radius: 6px; background: none; cursor: pointer; }
        #colors:not(:empty) { padding-left: 16px; border-left: 2px solid var(--divider-color); }
        #hubList:not(:empty) { border: 1px solid var(--divider-color); border-radius: 6px; padding: 4px 4px 4px 12px; }
        .hub-row { display: flex; align-items: center; min-height: 40px; }
        .hub-row input { flex: 1; min-width: 0; box-sizing: border-box; padding: 6px 4px; font: inherit; color: var(--primary-text-color); background: none; border: 0; border-bottom: 1px solid var(--divider-color); text-overflow: ellipsis; }
        .hub-row input::placeholder { color: inherit; opacity: 1; }
        .hub-row input:focus { outline: 0; border-bottom-color: var(--primary-color); }
        .hub-row input:focus::placeholder { opacity: 0.5; }
        .hub-row.is-hidden input { color: var(--secondary-text-color); text-decoration: line-through; }

        .plant-block { border:1px dashed var(--divider-color,#ddd); border-radius:6px; padding:6px; display:flex; flex-direction:column; gap:6px; }
        .plant-head  { display:flex; align-items:center; justify-content:space-between; }
        .plant-title { font-weight:600; }
        .plant-ctrls { display:flex; align-items:center; }
        :host { display: block; container-type: inline-size; }
        @container (max-width: 400px) { .icon-btn { padding: 6px 3px; } } /* phone: names keep their place */
      </style>
      <div class="wrap">
        <div id="titleHost"></div>
        <div id="toggleGrid"></div>
        <div id="colors"></div>
        <div id="lightHost"></div>
        <div id="sourceHost"></div>
        <div id="hubList"></div>
        <div id="single">
        <div class="btns btns--top">
          <button type="button" class="btn" id="toggleAllTop"></button>
        </div>
        <div id="plants"></div>
        <div class="btns">
          <button type="button" class="btn btn--main" id="add">${t("add_plant")}</button>
          <button type="button" class="btn" id="toggleAllBottom"></button>
        </div>
        </div>
      </div>`;

    // Build toggle rows: plain div + span + ha-switch via createElement.
    // ha-switch must be created via createElement (not innerHTML) so its
    // connectedCallback fires. checked is set after appending to DOM so the
    // element is fully upgraded before we touch its property.
    const grid = this.shadowRoot.getElementById("toggleGrid");
    let part = 0;
    for (const def of toggleDefs) {
      if (!def) { // the switches of the values stand under their own heading
        const line = document.createElement("div");
        line.className = "tog-head";
        line.textContent = part++ ? "" : t("values_shown");
        grid.appendChild(line);
        continue;
      }
      const [key, label, val] = def;
      const row = document.createElement("div");
      row.className = "tog-row";

      const span = document.createElement("span");
      span.textContent = label;

      const sw = document.createElement("ha-switch");
      sw.addEventListener("change", () => {
        if (key === "icon_colors") { this._switchColors(sw.checked); return; }
        if (VALUES.includes(key)) {
          const off = this._config.hide_values.filter((k) => k !== key);
          this._config = { ...this._config, hide_values: sw.checked ? off : [...off, key] };
        } else {
          this._config = { ...this._config, [key]: sw.checked };
        }
        this._emit();
      });

      row.append(span, sw);
      grid.appendChild(row);

      // Set checked after the element is connected to DOM so the
      // custom element upgrade has run and the property setter exists.
      requestAnimationFrame(() => { sw.checked = val; });
    }

    if (this._colors) this.shadowRoot.getElementById("colors").append(...this._colorRows());

    // Title field – committed on blur/Enter
    const titleForm = document.createElement("ha-form");
    titleForm.hass = this._makeHassProxy();
    titleForm.schema = [{ name: "title", selector: { text: {} } }];
    titleForm.data = { title: cfg.title };
    titleForm.computeLabel = () => t("lbl_title");
    let pendingTitle = cfg.title;
    const commitTitle = () => {
      const title = (pendingTitle || "").trim() || t("title");
      if (title !== this._config.title) { this._config = { ...this._config, title }; this._emit(); }
    };
    titleForm.addEventListener("value-changed", (e) => {
      e.stopPropagation();
      pendingTitle = e.detail?.value?.title;
      titleForm.data = { title: pendingTitle };
    });
    titleForm.addEventListener("keydown", (e) => { if (e.key === "Enter") commitTitle(); });
    titleForm.addEventListener("focusout", commitTitle);
    this.shadowRoot.getElementById("titleHost").append(titleForm);

    // Light: amount per day or current brightness, for the whole card
    const lightForm = document.createElement("ha-form");
    lightForm.hass = this._makeHassProxy();
    lightForm.schema = [{
      name: "light_as",
      required: true,
      selector: { select: { mode: "dropdown", options: [
        { value: "amount", label: t("light_amount") },
        { value: "lux", label: t("light_lux") },
      ] } },
    }];
    lightForm.data = { light_as: cfg.light_as };
    lightForm.computeLabel = () => t("lbl_light_as");
    lightForm.computeHelper = () => t("light_as_help");
    lightForm.addEventListener("value-changed", (e) => {
      e.stopPropagation();
      const light_as = e.detail?.value?.light_as || "amount";
      if (light_as === this._config.light_as) return;
      this._config = { ...this._config, light_as };
      lightForm.data = { light_as };
      this._emit();
    });
    this.shadowRoot.getElementById("lightHost").append(lightForm);

    // Source: all plants of a hub or room, or plants selected one by one
    const group = { hub: { config_entry: { integration: "plant_manager" } }, area: { area: { device: { integration: "plant_manager" } } } };
    const mode = group[this._source] && this._source;
    const sourceForm = document.createElement("ha-form");
    sourceForm.hass = this._makeHassProxy();
    sourceForm.schema = [
      {
        name: "source",
        required: true,
        selector: { select: { mode: "dropdown", options: [
          { value: "plants", label: t("source_plants") },
          { value: "hub", label: t("source_hub") },
          { value: "area", label: t("source_area") },
        ] } },
      },
      ...(mode ? [{ name: mode, required: true, selector: group[mode] }] : []),
    ];
    sourceForm.data = { source: mode || "plants", hub: cfg.hub, area: cfg.area };
    sourceForm.computeLabel = (s) => t(`lbl_${s.name}`);
    sourceForm.computeHelper = (s) => (s.name === "source" ? undefined : t(`${s.name}_help`));
    sourceForm.addEventListener("value-changed", (e) => {
      e.stopPropagation();
      const { source, hub, area } = e.detail?.value || {};
      const before = this._config;
      this._source = source;
      this._config = { ...this._config, hub: source === "hub" ? hub || "" : "", area: source === "area" ? area || "" : "" };
      if (this._config.hub !== before.hub || this._config.area !== before.area) this._emit();
      this._render();
    });
    this.shadowRoot.getElementById("sourceHost").append(sourceForm);
    if (mode) this.shadowRoot.getElementById("hubList").append(...this._hubList());
    // The list stays in the configuration, so switching back loses nothing
    this.shadowRoot.getElementById("single").hidden = !!mode;

    // Pflanzenliste
    const host = this.shadowRoot.getElementById("plants");
    host.innerHTML = "";
    const total = (cfg.plants || []).length;
    (cfg.plants || []).forEach((p, i) => host.appendChild(this._plantBlock(i, p, total)));

    this.shadowRoot.getElementById("add")?.addEventListener("click", () => this._addPlant());

    const anyExpanded = this._collapsedA.some((c) => !c);
    const toggleLabel = anyExpanded ? t("collapse_all") : t("expand_all");
    const wireToggle = (id) => {
      const btn = this.shadowRoot.getElementById(id);
      if (!btn) return;
      btn.textContent = toggleLabel;
      btn.addEventListener("click", () => this._toggleAllCollapsed());
    };
    wireToggle("toggleAllTop");
    wireToggle("toggleAllBottom");

    this._addTooltips();

    // Restore scroll position after DOM rebuild.
    if (scroller && scrollTop) {
      // requestAnimationFrame ensures the browser has painted the new layout
      // before we set scrollTop, so the element has its full scrollHeight.
      requestAnimationFrame(() => { scroller.scrollTop = scrollTop; });
    }
  }
}
