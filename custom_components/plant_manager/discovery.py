"""Sensorgeräte finden, die schon in Home Assistant sind, und neue Pflanzen vorschlagen."""
from __future__ import annotations

import asyncio

from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, discovery_flow, entity_registry as er

from .const import DOMAIN, SUBENTRY_PLANT

NEEDED = {"moisture", "conductivity"}
# Kommen viele Vorschläge auf einmal, zeigt eine offene Integrationsseite nur einen Teil davon
PAUSE = 0.2


@callback
def assigned_sources(hass: HomeAssistant) -> set[str]:
    """Alle Entitäten, die schon Quelle einer Pflanze sind."""
    return {
        source
        for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        for plant in entry.subentries.values()
        if plant.subentry_type == SUBENTRY_PLANT
        for source in (plant.data.get("sources") or {}).values()
        if source
    }


@callback
def async_scan(hass: HomeAssistant) -> None:
    """Freie Pflanzensensoren vorschlagen, überholte Vorschläge zurückziehen."""
    if not hass.config_entries.async_loaded_entries(DOMAIN):
        return
    classes: dict[str, set[str]] = {}
    entities: dict[str, set[str]] = {}
    for ent in er.async_get(hass).entities.values():
        if ent.domain != "sensor" or ent.disabled_by or not ent.device_id or ent.platform == DOMAIN:
            continue
        entities.setdefault(ent.device_id, set()).add(ent.entity_id)
        classes.setdefault(ent.device_id, set()).add(ent.device_class or ent.original_device_class or "")

    used = assigned_sources(hass)
    free = {
        device_id for device_id, found in classes.items()
        if NEEDED <= found and not entities[device_id] & used
    }
    suggested: set[str | None] = set()
    for flow in hass.config_entries.flow.async_progress_by_handler(DOMAIN):
        if flow["context"].get("source") == SOURCE_INTEGRATION_DISCOVERY:
            if (device_id := flow["context"].get("unique_id")) in free:
                suggested.add(device_id)
            else:
                hass.config_entries.flow.async_abort(flow["flow_id"])

    dev_reg = dr.async_get(hass)
    devices = [
        device for device_id in free - suggested
        if (device := dev_reg.async_get(device_id)) and not device.disabled_by
    ]
    if devices:
        devices.sort(key=lambda device: (device.name_by_user or device.name or "").casefold())
        hass.async_create_background_task(
            _async_suggest(hass, [device.id for device in devices]), f"{DOMAIN} suggestions"
        )


async def _async_suggest(hass: HomeAssistant, device_ids: list[str]) -> None:
    """Vorschläge nacheinander anlegen, doppelte beendet der Dialog selbst."""
    for device_id in device_ids:
        discovery_flow.async_create_flow(
            hass, DOMAIN,
            context={"source": SOURCE_INTEGRATION_DISCOVERY},
            data={"device_id": device_id},
        )
        await asyncio.sleep(PAUSE)
