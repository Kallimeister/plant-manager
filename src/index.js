// Entry point of custom_components/plant_manager/www/plant-manager-card.js
import "./pm-plant-card.js";
import { PMPictureCrop } from "./pm-picture-crop.js";

if (!customElements.get("ha-selector-plant_manager_crop")) customElements.define("ha-selector-plant_manager_crop", PMPictureCrop);
