"""Benachrichtigungs-Blueprint in der gewählten Sprache ablegen und mit der Integration aktuell halten.

Ein Blueprint kann nur eine Sprache enthalten. Deshalb liegt er der Integration in allen Sprachen bei, und
beim Start landet die passende Fassung im Ordner der Blueprints. Fassungen, die jemand angepasst hat, bleiben
unverändert: Jede ausgelieferte Datei enthält eine Prüfsumme über ihren eigenen Inhalt, die dann nicht mehr passt.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from pathlib import Path
from typing import Any

from homeassistant.components.automation import DOMAIN as AUTOMATION, automations_with_blueprint
from homeassistant.components.automation.helpers import async_get_blueprints
from homeassistant.const import SERVICE_RELOAD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.yaml import Input, load_yaml_dict

from .const import CONF_LANGUAGE
from .hubs import shared_options

_LOGGER = logging.getLogger(__name__)

SHIPPED = Path(__file__).parent / "blueprints"
# Hier liegt der Blueprint, wenn ihn niemand früher selbst importiert hat
OWN_PATH = "plant_manager/plant_notifications.yaml"
# Bis 2.0.0 ließ er sich von GitHub importieren und enthielt diese Adresse
SOURCE = re.compile(r"/Kallimeister/plant-manager/.+/plant_notifications_([\w-]+)\.yaml$", re.IGNORECASE)
CHECKSUM = "blueprint_checksum"
# Fassungen aus 2.0.0b1 bis b4, die noch keine Prüfsumme enthalten
RELEASED = frozenset({"52f8f319976a5321", "8ed66e1220e76fac"})


def _plain(value: Any) -> Any:
    if isinstance(value, Input):
        return {"!input": value.name}
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def checksum(data: dict) -> str:
    """Prüfsumme über den Inhalt, gleich gerechnet wie in scripts/build.mjs.

    Ohne sich selbst und ohne die Adresse, die Home Assistant beim Import eingetragen hat.
    """
    content = _plain(data)
    content.get("blueprint", {}).pop("source_url", None)
    if CHECKSUM in content.get("variables", {}):
        content["variables"].pop(CHECKSUM)
    text = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _untouched(data: dict) -> bool:
    actual = checksum(data)
    return actual in RELEASED or (data.get("variables") or {}).get(CHECKSUM) == actual


def shipped_file(language: str) -> Path:
    """Datei zur Sprache: genau diese, sonst ohne Region, sonst Englisch."""
    files = {file.stem.lower(): file for file in SHIPPED.glob("*.yaml")}
    language = language.lower()
    return files.get(language) or files.get(language.split("-")[0]) or files["en"]


def languages() -> list[str]:
    """Mitgelieferte Sprachen. Von Codes mit gleichem Inhalt, etwa „es“ und „es-419“, zählt nur der kürzeste."""
    codes = sorted((file.stem for file in SHIPPED.glob("*.yaml")), key=len, reverse=True)
    return sorted({shipped_file(code).read_bytes(): code for code in codes}.values())


def _language_of(data: dict) -> str | None:
    """Sprache einer Fassung, erkannt am Namen des Blueprints."""
    name = data["blueprint"].get("name")
    return next(
        (lang for lang in languages() if load_yaml_dict(shipped_file(lang))["blueprint"]["name"] == name), None
    )


def _write(file: Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def _update(folder: Path, chosen: str | None, system: str) -> tuple[list[str], list[str]]:
    """Veraltete Fassungen ersetzen. Ergebnis: geschriebene Pfade und angepasste, die bleiben, wie sie sind.

    Geschrieben wird die Datei, wie sie ist, und nicht über Home Assistant: Das ergänzt je nach Version
    Vorgaben in den Auswahlfeldern, und die Prüfsumme würde nicht mehr passen.
    """
    write: list[str] = []
    changed: list[str] = []
    language = chosen or system
    managed = False
    for file in sorted(folder.glob("**/*.yaml")):
        path = file.relative_to(folder).as_posix()
        try:
            data = load_yaml_dict(file)
            source = str(data["blueprint"].get("source_url") or "")
        except (HomeAssistantError, OSError, KeyError, AttributeError, TypeError):
            continue
        match = SOURCE.search(source)
        if not match and path != OWN_PATH and CHECKSUM not in (data.get("variables") or {}):
            continue
        if not _untouched(data):
            changed.append(path)
            continue
        managed = True
        # Wer früher eine bestimmte Sprache importiert hat, behält sie, bis er in den Einstellungen eine wählt
        imported = (match[1] if match else _language_of(data)) if path != OWN_PATH else None
        new = shipped_file(chosen or imported or system)
        # Mit einer Adresse würde z. B. Spook die Datei mit dem Stand auf GitHub vergleichen
        if source or checksum(load_yaml_dict(new)) != checksum(data):
            _write(file, new.read_text(encoding="utf-8"))
            write.append(path)
    if not managed and not (folder / OWN_PATH).exists():
        _write(folder / OWN_PATH, shipped_file(language).read_text(encoding="utf-8"))
        write.append(OWN_PATH)
    return write, changed


async def async_update_blueprint(hass: HomeAssistant) -> None:
    """Nach dem Start und einer neuen Sprachwahl aufrufen. Automationen, die eine ersetzte Fassung nutzen, werden neu geladen."""
    if AUTOMATION not in hass.config.components:
        return
    blueprints = async_get_blueprints(hass)
    try:
        write, changed = await hass.async_add_executor_job(
            _update, blueprints.blueprint_folder, shared_options(hass).get(CONF_LANGUAGE), hass.config.language
        )
        for path in changed:
            _LOGGER.info("Blueprint %s was changed by hand and is not updated", path)
        if write:
            _LOGGER.info("Blueprint written: %s", ", ".join(write))
            await blueprints.async_reset_cache()
        if any(automations_with_blueprint(hass, path) for path in write):
            await hass.services.async_call(AUTOMATION, SERVICE_RELOAD, blocking=True)
    except (HomeAssistantError, OSError) as err:
        _LOGGER.warning("The blueprint for notifications could not be updated: %s", err)
