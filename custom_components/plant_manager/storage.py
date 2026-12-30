from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util.file import write_utf8_file_atomic

from .const import CONF_DB_PATH, DEFAULT_META, DOMAIN, SENSOR_KINDS
from .database import DatabaseError, load_database

STORE_VERSION = 1
LIMIT_KEYS = ("low1", "low2", "high1", "high2", "min", "max")


class CustomDbError(HomeAssistantError):
    """Die Datei mit eigenen Arten ist nicht lesbar."""


def custom_db_path(hass: HomeAssistant, options) -> Path:
    return Path(options.get(CONF_DB_PATH) or hass.config.path(DOMAIN, "custom_profiles.json"))


def _load_custom(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as err:
        raise CustomDbError(str(err)) from err
    if not isinstance(data, dict):
        raise CustomDbError("no JSON object")
    return data


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _valid_profile(profile: Any) -> bool:
    """Leere Messwerte und leere Grenzen sind erlaubt, Text statt Zahl nicht."""
    if not isinstance(profile, dict):
        return False
    for kind in (*SENSOR_KINDS, "light_sum"):
        limits = profile.get(kind)
        if limits is None:
            continue
        if not isinstance(limits, dict):
            return False
        if any(limits.get(k) is not None and not _is_number(limits[k]) for k in LIMIT_KEYS):
            return False
    return True


def load_and_merge_profiles(
    custom_path: Path, imported_path: Path
) -> tuple[dict[str, Any], list[str]]:
    """Importierte und eigene Arten zusammenführen, die eigenen haben Vorrang.

    Fehlerhafte eigene Arten werden ausgelassen und als Problem gemeldet.
    """
    problems: list[str] = []
    try:
        custom = _load_custom(custom_path)
    except CustomDbError as err:
        custom = {}
        problems.append(str(err))

    own = custom.get("profiles") or {}
    if not isinstance(own, dict):
        problems.append("profiles")
        own = {}
    profiles: dict[str, Any] = {}
    origins: dict[str, str] = {}
    margins = None
    light_sums = True
    try:
        if imported := load_database(imported_path):
            profiles.update(imported[0])
            origins = dict.fromkeys(profiles, "imported")
            margins = imported[1]
            light_sums = any("light_sum" in profile for profile in imported[0].values())
    except DatabaseError:
        problems.append(imported_path.name)
    valid = {}
    for species, profile in own.items():
        if _valid_profile(profile):
            valid[species] = profile
        else:
            problems.append(species)

    _replace(profiles, valid)
    origins |= dict.fromkeys(valid, "own")
    origins = {name: origins[name] for name in profiles}

    meta = dict(DEFAULT_META)
    if isinstance(custom.get("meta"), dict):
        meta.update(custom["meta"])
    return {
        "profiles": profiles, "meta": meta, "margins": margins, "origins": origins,
        "light_sums": light_sums,  # False: Der Import stammt aus einer Version ohne Lichtmengen
    }, problems


def _replace(profiles: dict[str, Any], newer: dict[str, Any]) -> None:
    """Arten übernehmen, gleiche Namen mit anderer Großschreibung nicht doppelt führen."""
    names = {name.casefold() for name in newer}
    for name in [name for name in profiles if name.casefold() in names and name not in newer]:
        del profiles[name]
    profiles.update(newer)


def add_or_update_species(custom_path: Path, species: str, profile: dict[str, Any]) -> None:
    """Eine Art in der Datei mit eigenen Arten anlegen oder ändern.

    Ist die Datei nicht lesbar, bleibt sie unverändert (CustomDbError).
    """
    data = _load_custom(custom_path)
    if not isinstance(data.get("profiles"), dict):
        if data.get("profiles"):
            raise CustomDbError("profiles")
        data["profiles"] = {}
    data["profiles"][species] = profile
    custom_path.parent.mkdir(parents=True, exist_ok=True)
    write_utf8_file_atomic(str(custom_path), json.dumps(data, ensure_ascii=False, indent=2))


def plant_store(hass: HomeAssistant, entry_id: str) -> Store:
    """Ablage der Pflanzen bis Version 0.2.3, wird nur noch für den Umzug gelesen."""
    return Store(hass, STORE_VERSION, f"{DOMAIN}/{entry_id}_plants.json")


def make_uid(entry_id: str, plant_id: str, kind: str, id_version: int) -> str:
    return f"{entry_id}:{plant_id}:{kind}:v{id_version}"
