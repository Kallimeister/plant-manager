// Field "crop" of the plant dialog: choose the part of a picture that the card shows.
// Home Assistant renders a field of the type "x" with the element "ha-selector-x". Own elements work too,
// but this is not documented. If the element is missing, the field stays empty and the picture uncropped.
// Value: {x, y, size}, x and y as part of width and height, size as part of the shorter side.
const MAX_ZOOM = 5;
const clamp = (v, max) => Math.min(Math.max(v, 0), max);

export class PMPictureCrop extends HTMLElement {
  #parts; #drag; #crop = { x: 0, y: 0, size: 1 };
  #selector; #value; #label = "";

  set selector(v) { this.#selector = v?.plant_manager_crop; this.#load(); }
  set value(v) { this.#value = v; if (v) { this.#crop = { ...v }; this.#draw(); } }
  get value() { return this.#value; }
  set label(v) { this.#label = v ?? ""; this.#texts(); }

  connectedCallback() {
    if (this.#parts) return;
    this.attachShadow({ mode: "open" }).innerHTML = `
      <style>
        :host { display: block; }
        .row { display: flex; align-items: flex-end; gap: 16px; margin: 8px 0; }
        .frame, .thumb { position: relative; overflow: hidden; border-radius: 8px; flex: none; background: var(--secondary-background-color); }
        .frame { width: min(280px, 65%); aspect-ratio: 1; cursor: move; touch-action: none; }
        .frame:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
        .thumb { width: 84px; height: 84px; }
        img { position: absolute; max-width: none; user-select: none; pointer-events: none; }
        input { width: min(280px, 65%); margin: 4px 0; accent-color: var(--primary-color); }
      </style>
      <div class="label"></div>
      <div class="row"><div class="frame" tabindex="0" role="group"><img alt=""></div><div class="thumb"><img alt=""></div></div>
      <input type="range" min="1" max="${MAX_ZOOM}" step="0.01" value="1" aria-label="Zoom">`;
    const $ = (s) => this.shadowRoot.querySelector(s);
    this.#parts = { frame: $(".frame"), zoom: $("input"), label: $(".label"), images: [...this.shadowRoot.querySelectorAll("img")] };
    const { frame, zoom, images } = this.#parts;
    images[0].addEventListener("load", () => { if (!this.#value) this.#center(); this.#draw(); });
    zoom.addEventListener("input", () => this.#zoom(1 / zoom.value));
    frame.addEventListener("pointerdown", (e) => { frame.setPointerCapture(e.pointerId); this.#drag = [e.clientX, e.clientY]; });
    frame.addEventListener("pointermove", (e) => {
      if (!this.#drag) return;
      const [x, y] = this.#drag;
      this.#drag = [e.clientX, e.clientY];
      this.#move((x - e.clientX) / frame.clientWidth, (y - e.clientY) / frame.clientWidth);
    });
    for (const end of ["pointerup", "pointercancel"]) frame.addEventListener(end, () => { this.#drag = undefined; });
    frame.addEventListener("keydown", (e) => {
      const step = { ArrowLeft: [-0.02, 0], ArrowRight: [0.02, 0], ArrowUp: [0, -0.02], ArrowDown: [0, 0.02] }[e.key];
      if (step) { e.preventDefault(); this.#move(...step); }
    });
    this.#texts();
    this.#load();
  }

  // Width and height of the visible square as part of the picture
  #square(size = this.#crop.size) {
    const { naturalWidth: w, naturalHeight: h } = this.#parts.images[0];
    const side = size * Math.min(w, h);
    return [side / w, side / h];
  }
  #center() {
    const [w, h] = this.#square(1);
    this.#crop = { x: (1 - w) / 2, y: (1 - h) / 2, size: 1 };
  }
  #move(dx, dy) {
    const [w, h] = this.#square();
    this.#change(this.#crop.x + dx * w, this.#crop.y + dy * h, this.#crop.size);
  }
  #zoom(size) {
    const [w, h] = this.#square(), [nw, nh] = this.#square(size);
    this.#change(this.#crop.x + (w - nw) / 2, this.#crop.y + (h - nh) / 2, size);
  }
  #change(x, y, size) {
    if (!this.#parts.images[0].naturalWidth) return;
    const [w, h] = this.#square(size);
    this.#crop = { x: clamp(x, 1 - w), y: clamp(y, 1 - h), size };
    this.#draw();
    this.#value = { ...this.#crop };
    this.dispatchEvent(new CustomEvent("value-changed", { detail: { value: this.#value }, bubbles: true, composed: true }));
  }
  #load() {
    const url = this.#selector?.url;
    if (!this.#parts || !url || this.#parts.images[0].getAttribute("src") === url) return;
    for (const image of this.#parts.images) image.src = url;
  }
  #draw() {
    if (!this.#parts?.images[0].naturalWidth) return;
    const { x, y, size } = this.#crop, [w, h] = this.#square();
    for (const { style } of this.#parts.images) {
      style.width = `${100 / w}%`;
      style.left = `${-100 * x / w}%`;
      style.top = `${-100 * y / h}%`;
    }
    this.#parts.zoom.value = 1 / size;
  }
  #texts() {
    if (!this.#parts) return;
    this.#parts.label.textContent = this.#label;
    this.#parts.frame.setAttribute("aria-label", this.#label);
  }
}
