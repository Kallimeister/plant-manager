"""Hubs sind die Einträge der Integration. Pflanzen darin anlegen und zwischen ihnen verschieben."""
from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry, ConfigEntryState, ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import slugify

from .const import DOMAIN, SUBENTRY_PLANT

# Zugang zu Open Plantbook aus der Einrichtung, bis der erste Hub ihn speichert
FIRST_OPTIONS = f"{DOMAIN}_first_options"
DEFAULT_NAME = "Plant Manager"


@callback
def hubs(hass: HomeAssistant) -> list[ConfigEntry]:
    """Geladene Hubs, der allgemeine zuerst."""
    return sorted(
        hass.config_entries.async_loaded_entries(DOMAIN), key=lambda entry: entry.title != DEFAULT_NAME
    )


@callback
def find_hub(hass: HomeAssistant, name: str) -> ConfigEntry | None:
    wanted = name.strip().casefold()
    return next(
        (e for e in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
         if e.title.strip().casefold() == wanted),
        None,
    )


@callback
def shared_options(hass: HomeAssistant) -> Mapping[str, Any]:
    """Einstellungen gelten für alle Hubs. Gespeichert werden sie in jedem, damit keiner fehlen darf."""
    return next(
        (e.options for e in hass.config_entries.async_entries(DOMAIN, include_ignore=False) if e.options),
        hass.data.get(FIRST_OPTIONS, {}),
    )


@callback
def share_options(hass: HomeAssistant, options: dict[str, Any]) -> None:
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        hass.config_entries.async_update_entry(entry, options=options)


async def async_new_hub(hass: HomeAssistant, name: str) -> ConfigEntry:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_IMPORT}, data={"name": name}
    )
    return result["result"]


def new_plant_id(entry: ConfigEntry, name: str) -> str:
    used = {sub.unique_id for sub in entry.subentries.values()}
    base = plant_id = slugify(name) or "plant"
    number = 2
    while plant_id in used:
        plant_id = f"{base}-{number}"
        number += 1
    return plant_id


@callback
def add_plant(hass: HomeAssistant, entry: ConfigEntry, plant: dict[str, Any]) -> ConfigSubentry:
    subentry = ConfigSubentry(
        data=MappingProxyType(plant),
        subentry_type=SUBENTRY_PLANT,
        title=plant["name"],
        unique_id=new_plant_id(entry, plant["name"]),
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return subentry


@callback
def plant_device(hass: HomeAssistant, entry: ConfigEntry, plant_id: str | None) -> dr.DeviceEntry | None:
    """Gerät einer Pflanze, None solange der Hub sie noch nicht geladen hat."""
    device_registry = dr.async_get(hass)
    return next(
        (d for d in dr.async_entries_for_config_entry(device_registry, entry.entry_id)
         if (DOMAIN, f"{entry.entry_id}:{plant_id}") in d.identifiers),
        None,
    )


@callback
def common_placement(hass: HomeAssistant, entry: ConfigEntry) -> tuple[str | None, list[str]]:
    """Bereich und Labels, die alle Pflanzen eines Hubs haben. Danach richtet sich der Vorschlag für neue."""
    devices = [d for p in entry.subentries.values() if (d := plant_device(hass, entry, p.unique_id))]
    if not devices:
        return None, []
    areas = {device.area_id for device in devices}
    labels = set.intersection(*(set(device.labels) for device in devices))
    return areas.pop() if len(areas) == 1 else None, sorted(labels)


@callback
def assign_all(hass: HomeAssistant, entry: ConfigEntry, area: str | None, labels: list[str]) -> None:
    """Alle Pflanzen eines Hubs einem Bereich zuordnen und Labels ergänzen. Vorhandene Labels bleiben."""
    device_registry = dr.async_get(hass)
    for plant in entry.subentries.values():
        if device := plant_device(hass, entry, plant.unique_id):
            changes: dict[str, Any] = {"area_id": area} if area else {}
            device_registry.async_update_device(device.id, labels=set(device.labels) | set(labels), **changes)


@callback
def place_plant(
    hass: HomeAssistant, entry: ConfigEntry, plant_id: str | None, area: str | None, labels: list[str]
) -> None:
    """Bereich und Labels aus dem Pflanzendialog setzen. Das Gerät einer neuen Pflanze gibt es erst nach dem Laden."""
    if device := plant_device(hass, entry, plant_id):
        dr.async_get(hass).async_update_device(device.id, area_id=area, labels=set(labels))
    else:
        hass.data[DOMAIN]["placements"][entry.entry_id, plant_id] = (area, labels)


@callback
def place_waiting(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Nach dem Laden eines Hubs: Bereich und Labels neuer Pflanzen nachholen."""
    waiting = hass.data[DOMAIN]["placements"]
    for key in [key for key in waiting if key[0] == entry.entry_id]:
        if plant_device(hass, entry, key[1]):
            place_plant(hass, entry, key[1], *waiting.pop(key))


async def async_move_plant(
    hass: HomeAssistant, source: ConfigEntry, plant: ConfigSubentry, target: ConfigEntry, data: dict[str, Any]
) -> None:
    """Pflanze samt Gerät und Entitäten verschieben, Entitäts-IDs und Einstellungen bleiben gleich."""
    loaded = [e for e in (source, target) if e.state is ConfigEntryState.LOADED]
    unloaded: list[ConfigEntry] = []
    try:
        # Entladen, damit keine laufende Entität an der alten ID hängt
        for entry in loaded:
            if not await hass.config_entries.async_unload(entry.entry_id):
                raise HomeAssistantError(f"Could not unload {entry.title}")
            unloaded.append(entry)
        # Erst am Ziel anlegen, dann an der Quelle entfernen: So bleibt das Bild immer in Benutzung
        moved = add_plant(hass, target, data)
        reassign(
            hass, source, plant.unique_id,
            target, moved.unique_id, moved.subentry_id,
        )
        hass.config_entries.async_remove_subentry(source, plant.subentry_id)
    finally:
        for entry in unloaded:
            await hass.config_entries.async_setup(entry.entry_id)


@callback
def reassign(
    hass: HomeAssistant, source: ConfigEntry, plant_id: str,
    target: ConfigEntry, new_plant_id: str, subentry_id: str,
) -> None:
    """Registrierte Entitäten und das Gerät einer Pflanze einem Untereintrag zuordnen."""
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    old, new = f"{source.entry_id}:{plant_id}", f"{target.entry_id}:{new_plant_id}"
    device = plant_device(hass, source, plant_id)
    # Erst die Entitäten: Sonst löscht Home Assistant sie beim Umzug des Geräts
    for ent in er.async_entries_for_config_entry(ent_reg, source.entry_id):
        if ent.unique_id.startswith(f"{old}:"):
            changes: dict[str, Any] = {}
            if old != new:
                changes["new_unique_id"] = new + ent.unique_id.removeprefix(old)
            ent_reg.async_update_entity(
                ent.entity_id, config_entry_id=target.entry_id, config_subentry_id=subentry_id, **changes
            )
    if device:
        dev_reg.async_update_device(
            device.id,
            new_config_entry_id=target.entry_id,
            new_config_subentry_id=subentry_id,
            new_identifiers={(DOMAIN, new)},
        )
