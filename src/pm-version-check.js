// After an update, open pages keep the old script until they are loaded again, fields of the plant dialog
// can be missing then. After every new connection this asks the integration for its version and offers to reload.
import { t } from "./pm-i18n.js";

const RETRY_MS = 5000;
const RETRIES = 60; // Home Assistant accepts connections before the integration has started

async function check(connection, retries = RETRIES) {
  let version;
  try {
    ({ version } = await connection.sendMessagePromise({ type: "plant_manager/version" }));
  } catch (_) {
    if (retries) setTimeout(() => check(connection, retries - 1), RETRY_MS);
    return;
  }
  if (version === __VERSION__) return;
  document.querySelector("home-assistant")?.dispatchEvent(new CustomEvent("hass-notification", {
    detail: {
      id: "plant-manager-version",
      message: t("new_version"),
      duration: -1,
      dismissable: true,
      action: { text: t("reload"), action: () => location.reload() },
    },
  }));
}

if (!window.__PM_VERSION_CHECK) {
  window.__PM_VERSION_CHECK = true;
  Promise.resolve(window.hassConnection).then((hass) => {
    if (!hass?.conn) return;
    hass.conn.addEventListener("ready", () => check(hass.conn));
    check(hass.conn);
  }).catch(() => { /* not signed in */ });
}
