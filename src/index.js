// Entry point of custom_components/plant_manager/www/plant-manager-card.js
import "./pm-plant-card.js";
import { PMPictureField } from "./pm-picture-field.js";
import "./pm-version-check.js";

const PICTURE_FIELD = "ha-selector-plant_manager_picture";
if (!customElements.get(PICTURE_FIELD)) customElements.define(PICTURE_FIELD, PMPictureField);
