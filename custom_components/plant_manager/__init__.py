from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from types import MappingProxyType

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState, ConfigSubentry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.start import async_at_started
from homeassistant.loader import async_get_integration

from .blueprint import async_update_blueprint
from .const import DOMAIN, SUBENTRY_PLANT
from .database import database_path
from .discovery import async_scan
from .hubs import place_waiting, reassign, shared_options
from .pictures import PictureStore
from .services import async_setup_services
from .storage import custom_db_path, load_and_merge_profiles, plant_store

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Die Dashboard-Karte liegt der Integration bei und wird automatisch geladen
STATIC_URL = f"/{DOMAIN}"
STATIC_DIR = Path(__file__).parent / "www"


async def async_setup(hass: HomeAssistant, config) -> bool:
    # Statische Pfade lassen sich nicht entfernen, daher hier und nur einmal pro Start
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(STATIC_DIR), False)]
    )
    # Version in der URL, damit Browser nach einem Update die neue Datei laden
    integration = await async_get_integration(hass, DOMAIN)
    scan = Debouncer(
        hass, _LOGGER, cooldown=5, immediate=False, function=callback(lambda: async_scan(hass))
    )
    pictures = PictureStore(hass)
    await pictures.async_load()
    hass.data[DOMAIN] = {
        "pictures": pictures,
        "scan": scan,
        "reloading": set(),
        "placements": {},
    }

    async_setup_services(hass)

    # Offene Seiten behalten nach einem Update das alte Skript. Es fragt nach dem Neustart hier nach
    # der Version und bietet dann das Neuladen an (src/pm-version-check.js)
    @callback
    @websocket_api.websocket_command({"type": f"{DOMAIN}/version"})
    def _version(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
        connection.send_result(msg["id"], {"version": str(integration.version)})

    websocket_api.async_register_command(hass, _version)

    # Einmal pro Start und nicht pro Hub: Sonst fehlt das Skript auf Seiten, die ohne Hub oder
    # während des Neuladens eines Hubs geöffnet werden
    add_extra_js_url(hass, f"{STATIC_URL}/plant-manager-card.js?v={integration.version}")

    @callback
    def _registry_updated(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        if old_id := event.data.get("old_entity_id"):
            _follow_rename(hass, old_id, event.data["entity_id"])
        if hass.is_running:
            scan.async_schedule_call()

    hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _registry_updated)
    async_at_started(hass, callback(lambda _: scan.async_schedule_call()))
    async_at_started(hass, async_update_blueprint)
    return True


@callback
def _follow_rename(hass: HomeAssistant, old_id: str, new_id: str) -> None:
    """Quellen der Pflanzen anpassen, wenn eine Entität umbenannt wurde."""
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        for plant in list(entry.subentries.values()):
            sources = plant.data.get("sources") or {}
            if old_id in sources.values():
                hass.config_entries.async_update_subentry(
                    entry, plant,
                    data={
                        **plant.data,
                        "sources": {k: new_id if v == old_id else v for k, v in sources.items()},
                    },
                )
                _LOGGER.info("Source of plant '%s' renamed: %s -> %s", plant.title, old_id, new_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await _load_profiles(hass)
    _report_missing_limits(hass)
    _report_old_import(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    place_waiting(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_on_update))
    await hass.data[DOMAIN]["pictures"].async_cleanup()
    if hass.is_running:
        hass.data[DOMAIN]["scan"].async_schedule_call()
    return True


async def _on_update(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Nach Änderungen neu laden, mehrere kurz nacheinander nur einmal."""
    reloading = hass.data[DOMAIN]["reloading"]
    if entry.entry_id in reloading:
        return
    reloading.add(entry.entry_id)
    try:
        await asyncio.sleep(0.5)
    finally:
        reloading.discard(entry.entry_id)
    if hass.config_entries.async_get_entry(entry.entry_id):
        await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    # Artenprofile werden von allen Einträgen gemeinsam genutzt
    if ok and not any(
        other.state is ConfigEntryState.LOADED
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ):
        hass.data[DOMAIN].pop("profiles", None)
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await plant_store(hass, entry.entry_id).async_remove()
    _report_missing_limits(hass)
    if DOMAIN in hass.data:
        await hass.data[DOMAIN]["pictures"].async_cleanup()


async def _load_profiles(hass: HomeAssistant) -> None:
    path = custom_db_path(hass, shared_options(hass))
    merged, problems = await hass.async_add_executor_job(
        load_and_merge_profiles, path, database_path(hass)
    )
    hass.data[DOMAIN]["profiles"] = merged
    if problems:
        _LOGGER.warning("Skipped invalid species in %s: %s", path, ", ".join(problems))
        ir.async_create_issue(
            hass, DOMAIN, "custom_profiles_invalid",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="custom_profiles_invalid",
            translation_placeholders={"path": str(path), "problems": ", ".join(problems)},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, "custom_profiles_invalid")


@callback
def _report_missing_limits(hass: HomeAssistant) -> None:
    """Pflanzen melden, deren Art nicht (mehr) bekannt ist. Ohne Grenzwerte warnt nichts."""
    if not (profiles := hass.data.get(DOMAIN, {}).get("profiles")):
        ir.async_delete_issue(hass, DOMAIN, "limits_missing")
        return
    plants = sorted(
        f"{plant.title} ({species})"
        for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        for plant in entry.subentries.values()
        if (species := plant.data.get("species")) and species not in profiles["profiles"]
    )
    if not plants:
        ir.async_delete_issue(hass, DOMAIN, "limits_missing")
        return
    ir.async_create_issue(
        hass, DOMAIN, "limits_missing",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="limits_missing",
        translation_placeholders={"plants": ", ".join(plants[:20]) + (", …" if len(plants) > 20 else "")},
        learn_more_url="https://github.com/Kallimeister/plant-manager#2-choose-the-species",
    )


@callback
def _report_old_import(hass: HomeAssistant) -> None:
    """Datenbank neu importieren lassen, wenn der Import noch keine Lichtmengen enthält."""
    if hass.data[DOMAIN]["profiles"]["light_sums"]:
        ir.async_delete_issue(hass, DOMAIN, "database_outdated")
        return
    ir.async_create_issue(
        hass, DOMAIN, "database_outdated",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="database_outdated",
        learn_more_url="https://github.com/Kallimeister/plant-manager#import-a-plant-database",
    )


# --- Umzug von 0.2.3: jede Pflanze wird ein eigener Untereintrag ---
async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        # Die alte Datei bleibt liegen, damit ein Weg zurück möglich ist
        stored = await plant_store(hass, entry.entry_id).async_load() or {}
        plants = stored.get("plants") or {}
        known = {sub.unique_id: sub for sub in entry.subentries.values()}
        for plant_id, plant in plants.items():
            if plant_id not in known:
                known[plant_id] = ConfigSubentry(
                    data=MappingProxyType(dict(plant)),
                    subentry_type=SUBENTRY_PLANT,
                    title=plant.get("name") or plant_id,
                    unique_id=plant_id,
                )
                hass.config_entries.async_add_subentry(entry, known[plant_id])
            reassign(hass, entry, plant_id, entry, plant_id, known[plant_id].subentry_id)
        hass.config_entries.async_update_entry(entry, minor_version=2)
        _LOGGER.info("Moved %d plants of '%s' to their own entries", len(plants), entry.title)
    return True


# --- „Gerät löschen“ entfernt die Pflanze samt Entitäten ---
async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ConfigEntry, device: dr.DeviceEntry
) -> bool:
    for plant in entry.subentries.values():
        if (DOMAIN, f"{entry.entry_id}:{plant.unique_id}") in device.identifiers:
            hass.config_entries.async_remove_subentry(entry, plant.subentry_id)
            break
    # Das Gerät des Hubs gehört zum Eintrag und käme beim nächsten Start wieder
    return (DOMAIN, entry.entry_id) not in device.identifiers
