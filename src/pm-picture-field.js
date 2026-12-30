// Field "image_upload" of the plant dialog: upload a picture and choose the part that the card shows.
// Home Assistant renders a field of the type "x" with the element "ha-selector-x". Own elements work too,
// but this is not documented. The field therefore always reports a value, {} without a change. If it is
// missing, the element did not load, and config_flow.py asks for the picture with the standard field.
// Value: {file_id, x, y, size}, x and y as part of width and height, size as part of the shorter side.
import { t } from "./pm-i18n.js";

const MAX_ZOOM = 5;
const clamp = (v, max) => Math.min(Math.max(v, 0), max);
const previews = new Map(); // file_id -> address of the chosen file, survives a new form after an error

export class PMPictureField extends HTMLElement {
  #parts; #drag; #config = {}; #value; #file; #crop = { x: 0, y: 0, size: 1 };

  set selector(v) { this.#config = v?.plant_manager_picture ?? {}; this.#show(); }
  set value(v) {
    const before = this.#value;
    this.#value = v;
    if (before && !v) { this.#file = undefined; this.#show(); this.#emit({}); return; } // file was refused
    if (v?.file_id) this.#file = v.file_id;
    if (v?.size) this.#crop = { x: v.x, y: v.y, size: v.size };
    this.#show();
  }
  get value() { return this.#value; }
  set label(v) { this.labelText = v ?? ""; if (this.#parts) this.#parts.label.textContent = this.labelText; }

  connectedCallback() {
    if (!this.#parts) this.#build();
    setTimeout(() => { if (this.isConnected && !this.#value) this.#emit({}); });
  }

  #build() {
    this.attachShadow({ mode: "open" }).innerHTML = `
      <style>
        :host { display: block; }
        [hidden] { display: none !important; }
        .box { box-sizing: border-box; margin-top: 8px; padding: 16px; border: 1px dashed var(--outline-color, var(--divider-color)); border-radius: 8px; text-align: center; }
        .box.over { border-style: solid; border-color: var(--primary-color); }
        .frame { position: relative; overflow: hidden; width: min(280px, 100%); aspect-ratio: 1; margin: 0 auto; border-radius: 8px; background: var(--secondary-background-color); cursor: move; touch-action: none; }
        .frame:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
        img { position: absolute; max-width: none; user-select: none; pointer-events: none; }
        input[type=range] { display: block; width: min(280px, 100%); margin: 12px auto; accent-color: var(--primary-color); }
        .hint { margin: 8px 0 0; color: var(--secondary-text-color); font-size: 12px; line-height: 1.4; }
        .hint.error { color: var(--error-color); }
        button { font: inherit; font-size: 14px; font-weight: 500; cursor: pointer; border: 0; border-radius: 18px; padding: 8px 16px; color: var(--primary-color); background: none; }
        button.main { background: color-mix(in srgb, var(--primary-color) 15%, transparent); }
      </style>
      <div class="label"></div>
      <div class="box">
        <div class="crop" hidden><div class="frame" tabindex="0" role="group"><img alt=""></div>
          <input type="range" min="1" max="${MAX_ZOOM}" step="0.01" value="1" aria-label="Zoom"></div>
        <button type="button" class="main"></button><button type="button" class="discard" hidden></button>
        <p class="hint" aria-live="polite"></p>
        <input type="file" hidden>
      </div>`;
    const $ = (s) => this.shadowRoot.querySelector(s);
    this.#parts = {
      label: $(".label"), box: $(".box"), crop: $(".crop"), frame: $(".frame"), image: $("img"), zoom: $("input[type=range]"),
      pick: $(".main"), discard: $(".discard"), hint: $(".hint"), input: $("input[type=file]"),
    };
    const { label, box, frame, image, zoom, pick, discard, input } = this.#parts;
    label.textContent = this.labelText ?? "";
    discard.textContent = t("pic_discard");
    frame.setAttribute("aria-label", t("pic_hint"));

    pick.addEventListener("click", () => input.click());
    input.addEventListener("change", () => { this.#upload(input.files[0]); input.value = ""; });
    discard.addEventListener("click", () => { this.#remove(); this.#file = undefined; this.#show(); this.#emit({}); });
    for (const name of ["dragenter", "dragover", "dragleave", "drop"]) box.addEventListener(name, (e) => {
      e.preventDefault();
      box.classList.toggle("over", name.startsWith("dragenter") || name === "dragover");
      if (name === "drop") this.#upload(e.dataTransfer.files[0]);
    });

    image.addEventListener("load", () => {
      this.#parts.crop.hidden = false;
      if (!this.#value?.size) this.#start();
      this.#draw();
    });
    image.addEventListener("error", () => { this.#parts.crop.hidden = true; if (this.#file) this.#hint("pic_no_preview"); });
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
    this.#show();
  }

  async #upload(file) {
    if (!file) return;
    const { pick } = this.#parts;
    pick.disabled = true;
    this.#hint("pic_uploading");
    try {
      const body = new FormData();
      body.append("file", file);
      const answer = await this.hass.fetchWithAuth("/api/file_upload", { method: "POST", body });
      if (!answer.ok) throw new Error(answer.status);
      const { file_id } = await answer.json();
      this.#remove();
      previews.set(file_id, URL.createObjectURL(file));
      this.#file = file_id;
      this.#emit({ file_id });
      this.#show();
    } catch (_) {
      this.#hint("pic_failed", true);
    }
    pick.disabled = false;
  }
  // Delete a file that was uploaded in this dialog but is not wanted any more
  #remove() {
    if (!this.#file) return;
    URL.revokeObjectURL(previews.get(this.#file));
    previews.delete(this.#file);
    this.hass.callApi("DELETE", "file_upload", { file_id: this.#file }).catch(() => {});
  }
  #emit(value) {
    this.#value = value;
    this.dispatchEvent(new CustomEvent("value-changed", { detail: { value }, bubbles: true, composed: true }));
  }
  #hint(key, error = false) {
    this.#parts.hint.textContent = t(key);
    this.#parts.hint.classList.toggle("error", error);
  }

  #show() {
    if (!this.#parts) return;
    const { image, crop, input, pick, discard } = this.#parts;
    const url = this.#file ? previews.get(this.#file) : this.#config.url;
    input.accept = this.#config.accept ?? "image/*";
    pick.textContent = t(this.#file || url ? "pic_other" : "pic_upload");
    discard.hidden = !this.#file;
    this.#hint(url ? "pic_hint" : this.#file ? "pic_no_preview" : "pic_help");
    if (!url) { crop.hidden = true; image.removeAttribute("src"); }
    else if (image.getAttribute("src") !== url) image.src = url;
    else this.#draw();
  }
  // Width and height of the visible square as part of the picture
  #square(size = this.#crop.size) {
    const { naturalWidth: w, naturalHeight: h } = this.#parts.image;
    const side = size * Math.min(w, h);
    return [side / w, side / h];
  }
  // Saved part of the current picture, otherwise the middle
  #start() {
    if (!this.#file && this.#config.crop) { this.#crop = { ...this.#config.crop }; return; }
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
    if (!this.#parts.image.naturalWidth) return;
    const [w, h] = this.#square(size);
    this.#crop = { x: clamp(x, 1 - w), y: clamp(y, 1 - h), size };
    this.#draw();
    this.#emit({ ...(this.#file && { file_id: this.#file }), ...this.#crop });
  }
  #draw() {
    const { image: { naturalWidth, style }, zoom } = this.#parts;
    if (!naturalWidth) return;
    const { x, y, size } = this.#crop, [w, h] = this.#square();
    style.width = `${100 / w}%`;
    style.left = `${-100 * x / w}%`;
    style.top = `${-100 * y / h}%`;
    zoom.value = 1 / size;
  }
}
