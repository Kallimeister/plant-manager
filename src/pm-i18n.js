// pm-i18n.js – language from the Home Assistant profile
import LANGUAGES from "../languages.json";

// All texts live in /languages.json (one block per language).
const STR = Object.fromEntries(Object.entries(LANGUAGES).flatMap(([lang, block]) =>
  [lang, ...(block.also || [])].map((code) => [code.toLowerCase(), block.card || {}])));

// Language order: current HA profile language → HA's localStorage key → browser → "en".
// Resolved on every call, because "hass" may not exist yet when the module loads.
function _supported(raw) {
  // HA stores the value JSON-encoded ("\"de\""), so quotes are removed.
  const lang = String(raw || "").replace(/"/g, "").toLowerCase();
  return [lang, lang.split("-")[0]].find((code) => STR[code]) || null;
}

function _resolveLanguage() {
  try {
    const hass = document.querySelector("home-assistant")?.hass;
    const lang = _supported(hass?.locale?.language || hass?.language);
    if (lang) return lang;
  } catch (_) { /* no document */ }
  try {
    const lang = _supported(localStorage.getItem("selectedLanguage"));
    if (lang) return lang;
  } catch (_) { /* localStorage unavailable */ }
  try {
    const lang = _supported(navigator.language);
    if (lang) return lang;
  } catch (_) { /* navigator unavailable */ }
  return "en";
}

// "values" replaces placeholders such as {when}
export function t(key, values = {}) {
  const text = STR[_resolveLanguage()]?.[key] ?? STR.en[key] ?? key;
  return Object.entries(values).reduce((s, [name, value]) => s.replace(`{${name}}`, value), text);
}
