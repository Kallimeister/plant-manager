// Dates and times by the user's profile settings: language, date format, time format and time zone,
// with the same result as in the rest of Home Assistant.

// "local" is the time zone of the device, which Intl uses on its own
const zone = (hass) => (hass?.locale?.time_zone === "server" ? hass.config?.time_zone : undefined);
const language = (hass) => hass?.locale?.language || "en";
// With "system" the browser decides instead of the language
const localeFor = (hass, format) => (format === "system" ? undefined : language(hass));

function partsOf(hass, date, locale) {
  const parts = new Intl.DateTimeFormat(locale, { day: "numeric", month: "numeric", year: "numeric", timeZone: zone(hass) }).formatToParts(date);
  const get = (type) => parts.find((p) => p.type === type)?.value ?? "";
  return { parts, D: get("day"), M: get("month"), Y: get("year"), sep: get("literal") };
}

function formatDate(hass, date) {
  const format = hass?.locale?.date_format;
  const p = partsOf(hass, date, localeFor(hass, format));
  if (!["DMY", "MDY", "YMD"].includes(format)) return p.parts.map((x) => x.value).join("");
  return [...format].map((x) => p[x]).join(p.sep);
}

function formatTime(hass, date) {
  const format = hass?.locale?.time_format;
  const locale = localeFor(hass, format);
  const h12 = format === "12" || (format !== "24" && new Intl.DateTimeFormat(locale, { hour: "numeric" }).resolvedOptions().hour12);
  return new Intl.DateTimeFormat(language(hass), {
    hour: h12 ? "numeric" : "2-digit", minute: "2-digit", hourCycle: h12 ? "h12" : "h23", timeZone: zone(hass),
  }).format(date);
}

export function dateTime(hass, iso) {
  const date = new Date(iso);
  return `${formatDate(hass, date)}, ${formatTime(hass, date)}`;
}

// "today", "3 days ago": whole calendar days, that is what counts for watering
export function daysAgo(hass, iso, now = new Date()) {
  const day = (d) => { const p = partsOf(hass, d, "en-US"); return Date.UTC(+p.Y, p.M - 1, +p.D) / 864e5; };
  return new Intl.RelativeTimeFormat(language(hass), { numeric: "auto" }).format(day(new Date(iso)) - day(now), "day");
}
