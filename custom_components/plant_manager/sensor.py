from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import get_last_statistics, statistics_during_period
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_RECORDER_HOURLY_STATISTICS_GENERATED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.restore_state import ExtraStoredData, RestoredExtraData, RestoreEntity
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util, slugify

from . import evaluate
from .const import DOMAIN, ID_VERSION, KEYS, SENSOR_KINDS, SUBENTRY_PLANT
from .storage import make_uid

SILENT_AFTER = timedelta(hours=24)  # so lange darf kein Sensor der Pflanze schweigen
CHECK_INTERVAL = timedelta(minutes=15)
FIRST_LOOK_BACK = timedelta(days=60)  # so weit zurück werden Gießen und frühere Trockenphasen gesucht
LEVEL_HOURS = 6  # die Prognose geht vom Mittel der letzten Stunden aus, einzelne Werte schwanken


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    profiles = hass.data[DOMAIN]["profiles"]["profiles"]
    summary = HubSummary(entry)
    plants: list[list[PlantValue]] = []
    for plant in entry.subentries.values():
        if plant.subentry_type != SUBENTRY_PLANT:
            continue
        profile = profiles.get(plant.data.get("species"), {})
        values: list[PlantValue] = []
        values.extend(
            PlantValue(
                hass, entry.entry_id, plant.unique_id, plant.data, kind,
                evaluate.plant_limits(profile, plant.data.get("limits"), kind), values, summary.changed,
            )
            for kind in SENSOR_KINDS
        )
        plants.append(values)
        async_add_entities(values, config_subentry_id=plant.subentry_id)
    summary.plants = plants
    async_add_entities([summary])

    history = PlantHistory(hass, [value for values in plants for value in values])

    @callback
    def _check(_now: datetime) -> None:
        for values in plants:
            for value in values:
                value.check()

    @callback
    def _refresh(_: Event | HomeAssistant) -> None:
        entry.async_create_background_task(hass, history.async_refresh(), f"{DOMAIN} history")

    entry.async_on_unload(async_track_time_interval(hass, _check, CHECK_INTERVAL))
    entry.async_on_unload(hass.bus.async_listen(EVENT_RECORDER_HOURLY_STATISTICS_GENERATED, _refresh))
    entry.async_on_unload(async_at_started(hass, _refresh))


class PlantHistory:
    """Liest stündliche Mittelwerte aus der Langzeitstatistik.

    Damit überstehen Lichtmenge und letztes Gießen jeden Neustart, und Lücken bleiben als Lücken
    erkennbar. Bevorzugt wird die Statistik des Sensors, denn sie reicht oft weiter zurück als die Pflanze.
    """

    def __init__(self, hass: HomeAssistant, values: list[PlantValue]) -> None:
        self._hass = hass
        self._values = [value for value in values if value.source]
        self._first = True

    async def async_refresh(self) -> None:
        if "recorder" not in self._hass.config.components or not self._values:
            return
        now = dt_util.utcnow()
        by_kind = {kind: [v for v in self._values if v.kind == kind] for kind in ("moisture", "light")}
        spans = {
            "moisture": FIRST_LOOK_BACK if self._first else timedelta(days=3),
            "light": timedelta(days=evaluate.LIGHT_DAYS + 2),
        }
        unseen = {v.source for v in self._values if v.last_data is None} if self._first else set()
        read = await get_instance(self._hass).async_add_executor_job(
            self._read,
            {kind: (now - spans[kind], {i for v in values for i in (v.source, v.entity_id)})
             for kind, values in by_kind.items() if values},
            unseen,
        )
        self._first = False
        hours, last = read
        for value in self._values:
            if found := last.get(value.source):
                value.set_last_data(dt_util.utc_from_timestamp(found))
        for kind, values in by_kind.items():
            for value in values:
                rows = hours.get(kind, {})
                value.set_history({**rows.get(value.entity_id, {}), **rows.get(value.source, {})}, now)

    def _read(
        self, wanted: dict[str, tuple[datetime, set[str]]], unseen: set[str]
    ) -> tuple[dict[str, dict[str, dict[float, float]]], dict[str, float]]:
        hours = {
            kind: {
                entity_id: {row["start"]: row["mean"] for row in rows if row.get("mean") is not None}
                for entity_id, rows in statistics_during_period(
                    self._hass, start, None, ids, "hour", None, {"mean"}
                ).items()
            }
            for kind, (start, ids) in wanted.items()
        }
        last = {
            entity_id: rows[entity_id][0]["end"]
            for entity_id in unseen
            if (rows := get_last_statistics(self._hass, 1, entity_id, False, {"mean"})).get(entity_id)
        }
        return hours, last


class PlantValue(RestoreEntity, SensorEntity):
    """Ein Messwert einer Pflanze, mit Grenzwerten und Bewertung (chevron_level)."""

    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT  # Langzeitstatistik
    _attr_has_entity_name = True  # Anzeigename = Pflanze + übersetzter Messwert

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        plant_id: str,
        plant: Mapping[str, Any],
        kind: str,
        limits: dict[str, float],
        siblings: list[PlantValue],
        changed: Callable[[], None],
    ) -> None:
        self.hass = hass
        self.kind = kind
        self.plant_name: str = plant["name"]
        self.source: str | None = (plant.get("sources") or {}).get(kind)
        self.last_data: datetime | None = None
        self.level = 0
        self._level_since: datetime | None = None
        self._siblings = siblings
        self._changed = changed
        self._light: dict[str, float] = {}
        self._watered: datetime | None = None
        self._days: dict[int, float] = {}  # Tagesmittel der Bodenfeuchte
        self._dry_in: int | None = None
        self._added = False

        profiles = hass.data[DOMAIN]["profiles"]
        if kind == "battery" and not limits:
            try:
                limits = evaluate.explicit({"min": float(profiles["meta"].get("battery_warn")), "max": 100.0})
            except (TypeError, ValueError):
                pass
        self._limits = limits

        meta = KEYS[kind]
        self._attr_unique_id = make_uid(entry_id, plant_id, kind, ID_VERSION)
        self._attr_translation_key = kind
        # entity_id sprachunabhängig halten: Karte und Blueprint erkennen *_moisture usw.
        self.entity_id = f"sensor.{slugify(plant['name'])}_{kind}"
        self._attr_icon = meta["icon"]
        self._attr_device_class = SensorDeviceClass(meta["device_class"])
        self._attr_native_unit_of_measurement = meta["unit"]

        # min und max nennen die Warngrenzen noch einmal, für Karten und Vorlagen aus Version 1
        shown = dict(limits)
        if "low1" in limits:
            shown["min"] = limits["low1"]
        if "high1" in limits:
            shown["max"] = limits["high1"]
        self._fixed_attributes = {
            "species": plant.get("species"),
            "species_origin": profiles["origins"].get(plant.get("species")),
            "own_limits": bool((plant.get("limits") or {}).get(kind) or (
                kind == "light" and (plant.get("limits") or {}).get("light_sum"))),
            "image_path": plant.get("image_path"),
            "location_note": plant.get("location_note"),
            "limits": shown,
            "source_entity": self.source,
        }
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}:{plant_id}")},
            name=plant.get("name"),
            manufacturer="Plant Manager",
            model="Virtual Plant",
        )

    # ---------- Neustart ----------
    @property
    def extra_restore_state_data(self) -> ExtraStoredData:
        return RestoredExtraData({
            "last_data": self.last_data and self.last_data.isoformat(),
            "source": self.source,
            "level": self.level,
            "level_since": self._level_since and self._level_since.isoformat(),
            "light": self._light,
            "watered": self._watered and self._watered.isoformat(),
        })

    async def async_added_to_hass(self) -> None:
        if stored := await self.async_get_last_extra_data():
            data = stored.as_dict()
            if data.get("source") == self.source and self.last_data is None:  # ein anderer Sensor hat eine andere Vorgeschichte
                self.last_data = dt_util.parse_datetime(data.get("last_data") or "")
            self.level = data.get("level") or 0
            self._level_since = dt_util.parse_datetime(data.get("level_since") or "")
            self._light = self._light or data.get("light") or {}
            self._watered = self._watered or dt_util.parse_datetime(data.get("watered") or "")
        if self.source:
            @callback
            def _source_changed(_event: Event) -> None:
                was_silent = self.no_data_since
                self.check()
                if was_silent:  # die anderen Messwerte derselben Pflanze zeigen es auch an
                    for value in self._siblings:
                        if value is not self:
                            value.check()

            self.async_on_remove(async_track_state_change_event(self.hass, [self.source], _source_changed))
        self._added = True
        self.check()

    async def async_will_remove_from_hass(self) -> None:
        self._added = False

    # ---------- Zustand ----------
    @property
    def no_data_since(self) -> datetime | None:
        """Zeitpunkt des letzten Messwerts, wenn alle Sensoren der Pflanze zu lange schweigen."""
        seen = [value.last_data for value in self._siblings if value.last_data]
        if not seen or dt_util.utcnow() - max(seen) < SILENT_AFTER:
            return None
        return max(seen)

    @callback
    def set_last_data(self, when: datetime) -> None:
        """Letzter Messwert aus der Statistik, wenn der Sensor seit dem Anlegen noch keinen geliefert hat."""
        if self.last_data is None:
            self.last_data = when
            for value in self._siblings:
                value.check()

    @callback
    def set_history(self, hours: dict[float, float], now: datetime) -> None:
        if self.kind == "light":
            self._light = evaluate.light(hours, now, dt_util.get_default_time_zone())
        else:
            if (found := evaluate.last_watered(hours)) and (
                self._watered is None or found > self._watered.timestamp()
            ):
                self._watered = dt_util.utc_from_timestamp(found)
            self._forecast(hours, now)
        self.check()

    def _forecast(self, hours: dict[float, float], now: datetime) -> None:
        """Prognose für das nächste Gießen. Nach dem Start kommen nur noch die letzten Tage dazu."""
        zone = dt_util.get_default_time_zone()
        today = now.astimezone(zone).toordinal()
        means = evaluate.day_means(hours, zone)
        if self._days and hours:  # der erste gelesene Tag ist angeschnitten
            means.pop(datetime.fromtimestamp(min(hours), zone).toordinal(), None)
        first = today - FIRST_LOOK_BACK.days
        self._days = {day: mean for day, mean in {**self._days, **means}.items() if day >= first}
        recent = [v for start, v in hours.items() if start >= now.timestamp() - (LEVEL_HOURS + 1) * evaluate.HOUR]
        self._dry_in = evaluate.days_until_dry(
            self._days, sum(recent) / len(recent), today, self._limits
        ) if recent else None

    @callback
    def check(self) -> None:
        """Messwert lesen, bewerten und schreiben."""
        if not self._added:
            return
        value = None
        if self.source and (state := self.hass.states.get(self.source)):
            try:
                value = float(state.state)
            except ValueError:
                pass
            else:
                # Zahlen-Helfer melden sich nur beim Ändern, sie schweigen nie
                helper = not self.source.startswith("sensor.")
                self.last_data = dt_util.utcnow() if helper else state.last_reported
        self._attr_native_value = value

        level = (
            evaluate.light_level(self._light, self._limits) if self.kind == "light"
            else evaluate.chevron(value, self._limits)
        )
        if level != self.level or self._level_since is None:
            self._level_since = dt_util.utcnow()
        self.level = level

        attributes: dict[str, Any] = {
            **self._fixed_attributes,
            "chevron_level": level,
        }
        if since := self.no_data_since:
            attributes["no_data_since"] = since.isoformat()
        if self.kind == "moisture":
            attributes["last_watered"] = self._watered and self._watered.isoformat()
            # Unter der Grenze ist die Prognose überholt, ohne Messwerte bald auch
            attributes["water_in_days"] = self._dry_in if value is not None and level >= 0 and not since else None
        if self.kind == "light" and "sum" in self._light:
            bright = level > 0
            attributes |= {
                "level_since": self._level_since.isoformat(),  # gemeldet wird nur der Wechsel
                "light_sum": self._light["sum"],
                "light_days": self._light["days"],
                "light_base": self._light.get("base"),
                "light_peak": self._light.get("peak"),
                # Was bewertet wurde, für Karte und Benachrichtigung
                "rated_value": self._light["peak" if bright else "sum"],
                "rated_unit": "lx" if bright else "mmol/m²",
            }
        self._attr_extra_state_attributes = attributes

        self.async_write_ha_state()
        self._changed()


class HubSummary(SensorEntity):
    """Zählt die Pflanzen eines Hubs, die Wasser brauchen."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "needs_water"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:watering-can"

    def __init__(self, entry: ConfigEntry) -> None:
        self.plants: list[list[PlantValue]] = []
        self._attr_unique_id = f"{entry.entry_id}:needs_water"
        self.entity_id = f"sensor.{slugify(entry.title)}_needs_water"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Plant Manager",
            model="Hub",
            entry_type=DeviceEntryType.SERVICE,
        )
        self._added = False

    async def async_added_to_hass(self) -> None:
        self._added = True
        self._count()

    async def async_will_remove_from_hass(self) -> None:
        self._added = False

    @callback
    def changed(self) -> None:
        if self._added:
            before = (self._attr_native_value, self._attr_extra_state_attributes)
            self._count()
            if before != (self._attr_native_value, self._attr_extra_state_attributes):
                self.async_write_ha_state()

    @callback
    def _count(self) -> None:
        dry, critical, other, silent = [], [], [], []
        for values in self.plants:
            name = values[0].plant_name
            if values[0].no_data_since:
                silent.append(name)
                continue
            levels = {value.kind: value.level for value in values}
            if levels["moisture"] < 0:
                dry.append(name)
                if levels["moisture"] == -2:
                    critical.append(name)
            if levels["moisture"] > 0 or any(level for kind, level in levels.items() if kind != "moisture"):
                other.append(name)
        self._attr_native_value = len(dry)
        self._attr_extra_state_attributes = {
            "plants": sorted(dry),
            "critical": sorted(critical),
            "other_problems": sorted(other),
            "no_data": sorted(silent),
        }
