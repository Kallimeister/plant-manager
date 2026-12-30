from __future__ import annotations

from homeassistant.const import UnitOfConductivity

DOMAIN = "plant_manager"
ID_VERSION = 1  # für stabile unique_ids
SUBENTRY_PLANT = "plant"

CONF_DB_PATH = "custom_db_path"
CONF_IMAGE_DIR = "image_base_dir"
CONF_LANGUAGE = "blueprint_language"
CONF_PLANTBOOK_ID = "plantbook_client_id"
CONF_PLANTBOOK_SECRET = "plantbook_client_secret"

# Warnwert der Batterie, solange die Datei mit eigenen Arten keinen anderen nennt
DEFAULT_META = {"battery_warn": 10}

# Kein "status" mehr – nur echte Messwerte
SENSOR_KINDS = ("battery", "moisture", "conduct", "temp", "light")

# Eingabefelder für Grenzwerte: Zu dunkel gilt für die Lichtmenge am Tag, zu hell für die Helligkeit
LIMIT_FIELDS = tuple(
    (kind, level)
    for kind, levels in (
        ("moisture", ("low1", "low2", "high1", "high2")),
        ("conduct", ("low1", "low2", "high1", "high2")),
        ("temp", ("low1", "low2", "high1", "high2")),
        ("light_sum", ("low1", "low2")),
        ("light", ("high1", "high2")),
    )
    for level in levels
)

KEYS = {
    "battery":  {"device_class": "battery",      "unit": "%",   "icon": "mdi:battery"},
    "moisture": {"device_class": "humidity",     "unit": "%",   "icon": "mdi:water-percent"},
    "conduct":  {"device_class": "conductivity", "unit": UnitOfConductivity.MICROSIEMENS_PER_CM, "icon": "mdi:flower"},
    "temp":     {"device_class": "temperature",  "unit": "°C",  "icon": "mdi:thermometer"},
    "light":    {"device_class": "illuminance",  "unit": "lx",  "icon": "mdi:white-balance-sunny"},
}
