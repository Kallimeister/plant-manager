from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_INTEGRATION_DISCOVERY,
    ConfigEntry,
    ConfigFlow as HAConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
    selector,
)

from . import blueprint, database, evaluate, hubs, pictures, plantbook
from .const import (
    CONF_DB_PATH,
    CONF_IMAGE_DIR,
    CONF_LANGUAGE,
    CONF_PLANTBOOK_ID,
    CONF_PLANTBOOK_SECRET,
    DOMAIN,
    LIMIT_FIELDS,
    SENSOR_KINDS,
    SUBENTRY_PLANT,
)
from .storage import CustomDbError, add_or_update_species, custom_db_path, load_and_merge_profiles

IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")
NEW_HUB = "new_hub"
SYSTEM_LANGUAGE = "system"
SOURCE_DOMAINS = ["sensor", "number", "input_number"]

LIMIT_ICONS = {"moisture": ("💧", "%"), "conduct": ("⚡", "µS/cm"), "temp": ("🌡️", "°C"), "light": ("☀️", "")}

# Messwert -> Geräteklassen (beste zuerst) und Namensteile, falls die Klasse fehlt
SOURCE_HINTS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "battery": (("battery",), ("battery", "batterie", "akku")),
    "moisture": (("moisture", "humidity"), ("moisture", "soil", "boden", "feuchte", "feuchtigkeit")),
    "conduct": (("conductivity",), ("conduct", "leitf")),
    "temp": (("temperature",), ("temp",)),
    "light": (("illuminance",), ("illuminance", "light", "licht", "lux", "beleuchtung")),
}


# ---------- Vorschläge aus einem Sensorgerät ----------
def _pick_source(hass: HomeAssistant, device_id: str, kind: str) -> str | None:
    classes, names = SOURCE_HINTS[kind]
    best, best_score = None, 0
    for ent in er.async_entries_for_device(er.async_get(hass), device_id):
        if ent.domain not in SOURCE_DOMAINS:
            continue
        device_class = ent.device_class or ent.original_device_class
        if device_class in classes:
            score = 100 - classes.index(device_class)
        elif not device_class and any(n in (ent.original_name or ent.entity_id).lower() for n in names):
            score = 50
        else:
            continue
        if score > best_score:
            best, best_score = ent.entity_id, score
    return best


def _suggest_from_device(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    device = dr.async_get(hass).async_get(device_id)
    if not device:
        return {}
    return {
        "name": device.name_by_user or device.name or "",
        "area": device.area_id,
        "sources": {kind: _pick_source(hass, device_id, kind) for kind in SENSOR_KINDS},
    }


# ---------- Auswahlfelder ----------
def _area_name(hass: HomeAssistant, area_id: str | None) -> str:
    area = ar.async_get(hass).async_get_area(area_id) if area_id else None
    return area.name if area else ""


def _placement_fields() -> dict[Any, Any]:
    return {
        vol.Optional("area"): selector.AreaSelector(),
        vol.Optional("labels"): selector.LabelSelector(selector.LabelSelectorConfig(multiple=True)),
    }


def _access_fields() -> dict[Any, Any]:
    return {
        vol.Optional(CONF_PLANTBOOK_ID): str,
        vol.Optional(CONF_PLANTBOOK_SECRET): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        ),
    }


def _scan_images(base_dir: str) -> list[selector.SelectOptionDict]:
    base = Path(base_dir)
    if not base.is_dir():
        return []
    files = [p for p in base.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES]
    return [
        selector.SelectOptionDict(value=str(p), label=str(p.relative_to(base)))
        for p in sorted(files, key=lambda p: str(p).lower())
    ]


def _search_select(options: list, custom: bool = True) -> selector.SelectSelector:
    """Auswahl mit Suchfeld: Das zeigt Home Assistant nur, wenn eigene Eingaben erlaubt sind."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options, mode=selector.SelectSelectorMode.DROPDOWN, custom_value=custom
        )
    )


def _entity_select(device_class: str | None = None) -> selector.EntitySelector:
    config = selector.EntitySelectorConfig(domain=SOURCE_DOMAINS)
    if device_class:
        config["device_class"] = device_class
    return selector.EntitySelector(config)


def _limit_schema() -> dict[Any, Any]:
    return {
        vol.Optional(f"{kind}_{level}"): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=-50 if kind == "temp" else 0, step="any", mode=selector.NumberSelectorMode.BOX,
            )
        )
        for kind, level in LIMIT_FIELDS
    }


def _read_limits(data: dict[str, Any]) -> dict[str, dict[str, float]]:
    """Ausgefüllte Grenzwertfelder je Messwert."""
    limits: dict[str, dict[str, float]] = {}
    for kind, level in LIMIT_FIELDS:
        if (value := data.get(f"{kind}_{level}")) is not None:
            limits.setdefault(kind, {})[level] = value
    return limits


def _show_limits(profile: dict[str, Any] | None) -> str:
    """Grenzwerte einer Art in einer Zeile, ohne Wörter und damit in jeder Sprache lesbar."""
    if not profile:
        return "–"
    parts = []
    for kind, (icon, unit) in LIMIT_ICONS.items():
        limits = evaluate.plant_limits(profile, None, kind)
        shown = {level: f"{value:g}" for level, value in limits.items()}
        low = " / ".join(shown[level] for level in ("low2", "low1") if level in shown)
        high = " / ".join(shown[level] for level in ("high1", "high2") if level in shown)
        if kind == "light":
            low, high = low and f"{low} mmol/m²", high and f"{high} lx"
        if low or high:
            parts.append(f"{icon} {low or '…'} – {high or '…'} {unit}".strip())
    return " · ".join(parts) or "–"


def _limits_in_order(profile: dict[str, Any], own: dict[str, Any] | None = None) -> bool:
    for kind in SENSOR_KINDS:
        limits = evaluate.plant_limits(profile, own, kind)
        # Lichtmenge und Helligkeit haben verschiedene Einheiten und lassen sich nur je Seite vergleichen
        for side in ("low", "high") if kind == "light" else ("",):
            if not evaluate.in_order({level: v for level, v in limits.items() if level.startswith(side)}):
                return False
    return True


class PictureSelector(selector.Selector):
    """Bild hochladen und quadratisch zuschneiden, angezeigt von src/pm-picture-field.js."""

    selector_type = "plant_manager_picture"
    CONFIG_SCHEMA = vol.Schema({vol.Required("accept"): str, vol.Optional("url"): str, vol.Optional("crop"): dict})
    DATA_SCHEMA = vol.Schema({
        vol.Optional("file_id"): str,
        vol.Inclusive("x", "crop"): vol.All(vol.Coerce(float), vol.Range(min=0, max=1)),
        vol.Inclusive("y", "crop"): vol.All(vol.Coerce(float), vol.Range(min=0, max=1)),
        vol.Inclusive("size", "crop"): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=1)),
    })

    def __call__(self, data: Any) -> dict[str, Any]:
        return self.DATA_SCHEMA(data)


# ---------- Pflanzenformular, gemeinsam für Anlegen, Bearbeiten und Vorschläge ----------
class PlantFormMixin:
    """Fragt eine Pflanze ab und holt unbekannte Arten bei Open Plantbook."""

    hass: HomeAssistant
    _defaults: dict[str, Any]
    _input: dict[str, Any]
    _plant: dict[str, Any]
    _found: dict[str, str]
    _placeholders: dict[str, str] | None = None
    _upload_label: str | None = None  # steht im Formular für das hochgeladene Bild
    _picture: dict[str, Any] | None = None  # ganzes Bild und Ausschnitt eines neuen Bilds
    _uploads: tuple[str, ...] = ()  # in diesem Dialog hochgeladene Bilder

    def _target_entry(self, user_input: dict[str, Any]) -> ConfigEntry | None:
        raise NotImplementedError

    def _default_hub(self) -> ConfigEntry | None:
        """Vorgewählter Hub, None ohne Hub: Dann wird ein neuer angelegt."""
        return self._target_entry({})

    async def _async_save_plant(self, plant: dict[str, Any], hub: ConfigEntry):
        raise NotImplementedError

    def _placement(self) -> dict[str, Any]:
        """Vorschlag für Bereich und Labels: Bereich des Sensors, sonst was alle Pflanzen des Hubs haben."""
        hub = self._default_hub()
        area, labels = hubs.common_placement(self.hass, hub) if hub else (None, [])
        return {"area": self._defaults.get("area") or area, "labels": labels}

    def _place(self, entry: ConfigEntry, plant_id: str | None) -> None:
        """Bereich und Labels nur beim Speichern setzen, danach gelten Änderungen am Gerät."""
        hubs.place_plant(self.hass, entry, plant_id, self._input.get("area"), self._input.get("labels") or [])

    def _hub_field(self) -> dict[Any, Any]:
        """Hub der Pflanze, immer mit der Möglichkeit, einen neuen anzulegen."""
        default = self._default_hub()
        entries = hubs.hubs(self.hass)
        if default and default not in entries:
            entries.insert(0, default)
        options = [selector.SelectOptionDict(value=e.entry_id, label=e.title) for e in entries]
        options.append(selector.SelectOptionDict(value=NEW_HUB, label="New hub"))
        return {
            vol.Required("hub", default=default.entry_id if default else NEW_HUB): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=options, mode=selector.SelectSelectorMode.DROPDOWN, translation_key="hub"
                )
            )
        }

    async def async_step_hub(self, user_input: dict[str, Any] | None = None):
        """Name für einen neuen Hub, vorgeschlagen wird der Raum der Pflanze."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not (name := user_input["hub_name"].strip()):
                errors["hub_name"] = "name_required"
            elif hubs.find_hub(self.hass, name):
                errors["hub_name"] = "hub_exists"
            else:
                return await self._async_save_plant(self._plant, await hubs.async_new_hub(self.hass, name))
        names = _area_name(self.hass, self._input.get("area")), self._plant["location_note"]
        suggested = next((name for name in names if name and not hubs.find_hub(self.hass, name)), "")
        return self.async_show_form(
            step_id="hub",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required("hub_name"): str}), user_input or {"hub_name": suggested}
            ),
            errors=errors,
            description_placeholders={"name": self._plant["name"]},
        )

    async def async_step_plant(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        placeholders = dict(self._placeholders or {})
        if user_input is not None:
            self._input = user_input
            species = (user_input.get("species") or "").strip()
            if not user_input["name"].strip():
                errors["name"] = "name_required"
            elif not await self._async_limits_in_order(species):
                errors["base"] = "limits_order"
            elif not species or species in await self._async_species() or species == self._defaults.get("species"):
                if await self._async_take_upload(errors):
                    return await self._async_finish(species)
            elif not plantbook.credentials(self.hass):
                errors["species"] = "species_unknown"
            else:
                try:
                    self._found = await plantbook.async_search(self.hass, species)
                except plantbook.PlantbookError as err:
                    errors["base"] = str(err)
                else:
                    if not self._found:
                        errors["species"] = "species_not_found"
                    elif await self._async_take_upload(errors):
                        return await self.async_step_plantbook()

        plant = self._defaults
        sources = plant.get("sources") or {}
        images = await self.hass.async_add_executor_job(
            _scan_images,
            hubs.shared_options(self.hass).get(CONF_IMAGE_DIR)
            or self.hass.config.path("www", "plant-pictures"),
        )

        picture = plant.get("image_path")
        field = {"accept": pictures.ACCEPT}
        full, url = await self._async_full_picture()
        if url:
            field["url"] = url
            if full == plant.get("image_full") and plant.get("image_crop"):
                field["crop"] = plant["image_crop"]
        if pictures.is_uploaded(picture):
            # Die Auswahl zeigt den Wert statt der Beschriftung, daher ein lesbarer Platzhalter
            picture = self._upload_label = f"Upload: {plant['name']}"
            images.insert(0, selector.SelectOptionDict(value=picture, label=picture))

        fields: dict[Any, Any] = {
            **self._hub_field(),
            vol.Required("name"): str,
            # Freiwillig: Ohne importierte Datenbank ist die Liste am Anfang leer
            vol.Optional("species"): _search_select(sorted(await self._async_species(), key=str.lower)),
            vol.Optional("image_upload"): PictureSelector(field),
            vol.Optional("image_path"): _search_select(images),
            **_placement_fields(),
            vol.Optional("location_note"): str,
            vol.Optional("src_moisture"): _entity_select(),
            vol.Optional("src_conduct"): _entity_select(),
            vol.Optional("src_temp"): _entity_select("temperature"),
            vol.Optional("src_light"): _entity_select("illuminance"),
            vol.Optional("src_battery"): _entity_select("battery"),
            vol.Optional("own_limits"): section(vol.Schema(_limit_schema()), {"collapsed": True}),
        }
        placeholders["species_limits"] = _show_limits((await self._async_species()).get(plant.get("species")))
        if user_input and "image_upload" in errors:  # die Datei ist verbraucht
            user_input = {key: value for key, value in user_input.items() if key != "image_upload"}
        suggested = user_input or {
            "name": plant.get("name"),
            "species": plant.get("species"),
            "image_path": picture,
            **self._placement(),
            "location_note": plant.get("location_note"),
            **{f"src_{kind}": sources.get(kind) for kind in SENSOR_KINDS},
            "own_limits": {
                f"{kind}_{level}": value
                for kind, levels in (plant.get("limits") or {}).items()
                for level, value in levels.items()
            },
        }
        return self.async_show_form(
            step_id="plant",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), suggested),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_plantbook(self, user_input: dict[str, Any] | None = None):
        """Treffer von Open Plantbook zur Auswahl, Grenzwerte werden übernommen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if (pid := user_input.get("pid")) not in self._found:
                errors["pid"] = "species_not_found" if pid else "species_required"
            else:
                try:
                    species, profile = await plantbook.async_profile(self.hass, pid)
                    path = custom_db_path(self.hass, hubs.shared_options(self.hass))
                    await self.hass.async_add_executor_job(add_or_update_species, path, species, profile)
                except plantbook.PlantbookError as err:
                    errors["base"] = str(err)
                except CustomDbError:
                    errors["base"] = "custom_db_unreadable"
                else:
                    return await self._async_finish(species)

        options = [
            selector.SelectOptionDict(value=pid, label=name)
            for pid, name in sorted(self._found.items(), key=lambda item: item[1].lower())
        ]
        return self.async_show_form(
            step_id="plantbook",
            data_schema=vol.Schema({vol.Optional("pid"): _search_select(options)}),
            errors=errors,
            description_placeholders={
                "count": str(len(options)),
                "search": self._input["species"],
                "url": "https://open.plantbook.io",
            },
        )

    async def _async_limits_in_order(self, species: str) -> bool:
        """Eigene Grenzen müssen untereinander und zu den übrigen der Art passen."""
        own = _read_limits(self._input.get("own_limits") or {})
        return _limits_in_order((await self._async_species()).get(species) or {}, own)

    async def _async_species(self) -> dict[str, Any]:
        if profiles := self.hass.data.get(DOMAIN, {}).get("profiles"):
            return profiles["profiles"]
        path = custom_db_path(self.hass, hubs.shared_options(self.hass))
        merged, _ = await self.hass.async_add_executor_job(
            load_and_merge_profiles, path, database.database_path(self.hass)
        )
        return merged["profiles"]

    async def _async_take_upload(self, errors: dict[str, str]) -> bool:
        """Hochgeladenes oder neu zugeschnittenes Bild ablegen. Eine neue Datei hat Vorrang vor der Auswahl."""
        crop = dict(self._input.get("image_upload") or {})
        file_id = crop.pop("file_id", None)
        name, current = self._input["name"], self._defaults.get("image_path")
        store = self.hass.data[DOMAIN]["pictures"]
        try:
            if file_id:
                full = path = await store.async_add(file_id, name)
                self._uploads += (full,)
            elif crop and current and self._input.get("image_path") in (current, self._upload_label):
                full, _ = await self._async_full_picture()
            else:
                return True
            if crop:
                path = await store.async_crop(full, crop, name)
                self._uploads += (path,)
        except pictures.PictureError:
            errors["image_upload"] = "picture_invalid"
            return False
        self._input = {**self._input, "image_path": path}
        self._picture = {"image_full": full, "image_crop": crop} if crop else {}
        return True

    async def _async_full_picture(self) -> tuple[str, str | None]:
        """Ganzes Bild der Pflanze und seine Adresse. Ohne eigenes ganzes Bild gilt das gezeigte."""
        for key in ("image_full", "image_path"):
            if path := self._defaults.get(key):
                if url := await self.hass.async_add_executor_job(pictures.preview_url, self.hass, path):
                    return path, url
        return self._defaults.get("image_path") or "", None

    async def _async_finish(self, species: str):
        data = self._input
        picture = (data.get("image_path") or "").strip()
        if picture and picture == self._upload_label:
            picture = self._defaults["image_path"]
        details = self._picture
        if details is None and picture == self._defaults.get("image_path"):
            details = {key: self._defaults[key] for key in ("image_full", "image_crop") if key in self._defaults}
        self._plant = {
            **(details or {}),
            "name": data["name"].strip(),
            "species": species,
            "image_path": picture,
            "location_note": (data.get("location_note") or "").strip(),
            "sources": {kind: data.get(f"src_{kind}") for kind in SENSOR_KINDS},
            "limits": _read_limits(data.get("own_limits") or {}),
        }
        if "image_upload" not in data:  # Das eigene Feld meldet immer einen Wert, es wurde nicht geladen
            return await self.async_step_picture()
        return await self._async_choose_hub()

    async def async_step_picture(self, user_input: dict[str, Any] | None = None):
        """Rückfall: Bild mit dem normalen Feld von Home Assistant hochladen, ohne Vorschau."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not (file_id := user_input.get("image_upload")):
                return await self._async_choose_hub()
            try:
                path = await self.hass.data[DOMAIN]["pictures"].async_add(file_id, self._plant["name"])
            except pictures.PictureError:
                errors["image_upload"] = "picture_invalid"
            else:
                self._uploads += (path,)
                self._plant["image_path"] = path
                self._plant.pop("image_full", None)
                self._plant.pop("image_crop", None)
                return await self._async_choose_hub()
        return self.async_show_form(
            step_id="picture",
            data_schema=vol.Schema({
                vol.Optional("image_upload"): selector.FileSelector(
                    selector.FileSelectorConfig(accept=pictures.ACCEPT)
                ),
            }),
            errors=errors,
        )

    async def _async_release_uploads(self) -> None:
        paths, self._uploads = self._uploads, ()
        if paths and (store := self.hass.data.get(DOMAIN, {}).get("pictures")):
            await store.async_release(list(paths))

    @callback
    def async_remove(self) -> None:
        """Dialog beendet oder abgebrochen: hochgeladene Bilder ohne Pflanze wegräumen."""
        if self._uploads:
            self.hass.async_create_task(self._async_release_uploads())

    async def _async_choose_hub(self):
        data, hub = self._input, None
        if data["hub"] != NEW_HUB:
            # Der gewählte Hub kann gelöscht worden sein, während der Dialog offen war
            hub = self.hass.config_entries.async_get_entry(data["hub"]) or self._default_hub()
        if hub is None:
            return await self.async_step_hub()
        return await self._async_save_plant(self._plant, hub)


# ---------- Pflanze anlegen und bearbeiten ----------
class PlantSubentryFlow(PlantFormMixin, ConfigSubentryFlow):
    def _target_entry(self, user_input: dict[str, Any]) -> ConfigEntry:
        return self.hass.config_entries.async_get_known_entry(self.handler[0])

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        if user_input is not None:
            device_id = user_input.get("source_device")
            self._defaults = _suggest_from_device(self.hass, device_id) if device_id else {}
            return await self.async_step_plant()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Optional("source_device"): selector.DeviceSelector(
                    selector.DeviceSelectorConfig(
                        entity=[selector.EntityFilterSelectorConfig(domain="sensor")]
                    )
                ),
            }),
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        self._defaults = dict(self._get_reconfigure_subentry().data)
        return await self.async_step_plant()

    def _placement(self) -> dict[str, Any]:
        if self.source != "reconfigure":
            return super()._placement()
        plant = self._get_reconfigure_subentry()
        device = hubs.plant_device(self.hass, self._target_entry({}), plant.unique_id)
        return {"area": device.area_id, "labels": sorted(device.labels)} if device else {}

    async def _async_save_plant(self, plant: dict[str, Any], hub: ConfigEntry) -> SubentryFlowResult:
        entry = self._target_entry({})
        if self.source == "reconfigure":
            subentry = self._get_reconfigure_subentry()
            self._place(entry, subentry.unique_id)
            if hub is entry:
                return self.async_update_and_abort(entry, subentry, title=plant["name"], data=plant)
            await hubs.async_move_plant(self.hass, entry, subentry, hub, plant)
            return self.async_abort(
                reason="plant_moved", description_placeholders={"name": plant["name"], "hub": hub.title}
            )
        if hub is entry:
            plant_id = hubs.new_plant_id(entry, plant["name"])
            self._place(entry, plant_id)
            return self.async_create_entry(title=plant["name"], data=plant, unique_id=plant_id)
        self._place(hub, hubs.new_plant_id(hub, plant["name"]))
        hubs.add_plant(self.hass, hub, plant)
        return self.async_abort(reason="plant_added", description_placeholders={"name": plant["name"]})


# ---------- Pflanzendatenbank importieren, bei der Einrichtung oder später ----------
class ImportMixin:
    hass: HomeAssistant
    _imported: tuple[int, list[str]]
    _first_setup = False

    async def _async_imported(self) -> ConfigFlowResult:
        raise NotImplementedError

    def _margins(self) -> dict[str, float] | None:
        """Abstände der importierten Datenbank, None ohne Import."""
        return self.hass.data.get(DOMAIN, {}).get("profiles", {}).get("margins")

    async def async_step_import_database(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Selbst heruntergeladene CSV-Datei mit Arten übernehmen."""
        errors: dict[str, str] = {}
        margins = self._margins()
        if user_input is not None:
            file_id = user_input.get("database_file")
            if not file_id and not margins:
                if self._first_setup:
                    return await self.async_step_start()
                errors["database_file"] = "database_required"
            else:
                try:
                    self._imported = await self.hass.async_add_executor_job(
                        database.import_database, self.hass, file_id,
                        {kind: user_input[f"margin_{kind}"] for kind in database.DEFAULT_MARGINS},
                    )
                except database.DatabaseError:
                    errors["database_file"] = "database_invalid"
                else:
                    return await self.async_step_import_done()

        shown = margins or database.DEFAULT_MARGINS
        schema = vol.Schema({
            vol.Optional("database_file"): selector.FileSelector(
                selector.FileSelectorConfig(accept=database.ACCEPT)
            ),
            **{
                vol.Required(f"margin_{kind}", default=shown[kind]): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=most, step="any", unit_of_measurement=unit,
                        mode=selector.NumberSelectorMode.BOX,
                    )
                )
                for kind, most, unit in (
                    ("moisture", 50, "%"), ("conduct", 2000, "µS/cm"), ("temp", 20, "°C"), ("light", 50, "%"),
                )
            },
        })
        return self.async_show_form(
            step_id="import_database",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
            description_placeholders={"url": database.DOWNLOAD_URL},
        )

    async def async_step_import_done(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ergebnis des Imports anzeigen."""
        if user_input is not None:
            return await self._async_imported()
        count, skipped = self._imported
        path = custom_db_path(self.hass, hubs.shared_options(self.hass))
        merged, _ = await self.hass.async_add_executor_job(
            load_and_merge_profiles, path, database.database_path(self.hass)
        )
        if DOMAIN in self.hass.data:  # ohne Hub lädt sonst niemand die neuen Arten
            self.hass.data[DOMAIN]["profiles"] = merged
        names = ", ".join(skipped[:10]) + (", …" if len(skipped) > 10 else "")
        return self.async_show_form(
            step_id="import_done",
            data_schema=vol.Schema({}),
            description_placeholders={
                "count": str(count),
                "skipped": f"{len(skipped)} ({names})" if skipped else "0",
                "own": str(sum(origin == "own" for origin in merged["origins"].values())),
                "path": str(path),
            },
        )


# ---------- Integration einrichten, Vorschläge annehmen ----------
class ConfigFlow(ImportMixin, PlantFormMixin, HAConfigFlow, domain=DOMAIN):
    VERSION = 1
    MINOR_VERSION = 2  # 2: jede Pflanze ist ein eigener Untereintrag
    _first_setup = True
    _start_done = False  # Frage nach Pflanzendaten beantwortet
    _access_kept = False

    # ----- Vor dem ersten Hub: Woher kommen die Arten? -----
    async def _async_needs_data(self) -> bool:
        return not self._start_done and not hubs.hubs(self.hass) and not await self._async_species()

    async def async_step_start(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(
            step_id="start", menu_options=["import_database", "plantbook_access", "skip_data"]
        )

    async def async_step_skip_data(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Weiter mit dem ersten Hub oder der vorgeschlagenen Pflanze."""
        self._start_done = True
        if self.source == SOURCE_INTEGRATION_DISCOVERY:
            return await self.async_step_plant()
        return await self.async_step_user()

    async def _async_imported(self) -> ConfigFlowResult:
        return await self.async_step_skip_data()

    async def async_step_plantbook_access(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Zugang prüfen und merken, gespeichert wird er mit dem ersten Hub."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client_id = (user_input.get(CONF_PLANTBOOK_ID) or "").strip()
            secret = (user_input.get(CONF_PLANTBOOK_SECRET) or "").strip()
            if not client_id and not secret:
                return await self.async_step_start()
            try:
                await plantbook.async_token(self.hass, client_id, secret)
            except plantbook.PlantbookError as err:
                errors["base"] = str(err)
            else:
                self.hass.data[hubs.FIRST_OPTIONS] = {
                    CONF_PLANTBOOK_ID: client_id, CONF_PLANTBOOK_SECRET: secret,
                }
                self._access_kept = True
                return await self.async_step_skip_data()
        return self.async_show_form(
            step_id="plantbook_access",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(_access_fields()), user_input or {}),
            errors=errors,
            description_placeholders={"url": "https://open.plantbook.io"},
        )

    @callback
    def async_remove(self) -> None:
        super().async_remove()
        if self._access_kept:
            self.hass.data.pop(hubs.FIRST_OPTIONS, None)

    async def async_step_plant(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None and await self._async_needs_data():
            return await self.async_step_start()
        return await super().async_step_plant(user_input)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None and await self._async_needs_data():
            return await self.async_step_start()
        errors: dict[str, str] = {}
        if user_input is not None:
            if not (name := user_input["hub_name"].strip()):
                errors["hub_name"] = "name_required"
            elif hubs.find_hub(self.hass, name):
                errors["hub_name"] = "hub_exists"
            else:
                return self.async_create_entry(
                    title=name, data={}, options=dict(hubs.shared_options(self.hass))
                )
        suggested = "" if hubs.find_hub(self.hass, hubs.DEFAULT_NAME) else hubs.DEFAULT_NAME
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required("hub_name"): str}), user_input or {"hub_name": suggested}
            ),
            errors=errors,
        )

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        """Neuer Hub aus dem Pflanzendialog."""
        return self.async_create_entry(
            title=import_data["name"], data={}, options=dict(hubs.shared_options(self.hass))
        )

    async def async_step_integration_discovery(self, discovery_info: dict[str, Any]) -> ConfigFlowResult:
        device_id = discovery_info["device_id"]
        await self.async_set_unique_id(device_id)
        self._abort_if_unique_id_configured()
        self._defaults = _suggest_from_device(self.hass, device_id)
        if not self._defaults or not hubs.hubs(self.hass):
            return self.async_abort(reason="no_device")
        self._placeholders = {"name": self._defaults["name"]}
        self.context["title_placeholders"] = self._placeholders
        return await self.async_step_plant()

    def _target_entry(self, user_input: dict[str, Any]) -> ConfigEntry | None:
        hub = self.hass.config_entries.async_get_entry(user_input.get("hub") or "")
        return hub or self._default_hub()

    def _default_hub(self) -> ConfigEntry | None:
        """Der Hub, der wie der Bereich des Sensors heißt, sonst der allgemeine, None ohne Hub."""
        entries = hubs.hubs(self.hass)
        area = _area_name(self.hass, self._defaults.get("area")).strip().casefold()
        return next((e for e in entries if e.title.strip().casefold() == area), entries[0] if entries else None)

    async def _async_save_plant(self, plant: dict[str, Any], hub: ConfigEntry) -> ConfigFlowResult:
        self._place(hub, hubs.new_plant_id(hub, plant["name"]))
        hubs.add_plant(self.hass, hub, plant)
        return self.async_abort(reason="plant_added", description_placeholders={"name": plant["name"]})

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_PLANT: PlantSubentryFlow}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return OptionsFlowHandler()


# ---------- Einstellungen und eigene Arten ----------
class OptionsFlowHandler(ImportMixin, OptionsFlow):
    async def _async_imported(self) -> ConfigFlowResult:
        return self._finish_species()

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        menu = ["settings", "add_species", "import_database"]
        if self.config_entry.subentries:
            menu.insert(0, "assign")
        if self._margins():
            menu.append("remove_database")
        return self.async_show_menu(step_id="init", menu_options=menu)

    async def async_step_assign(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Bereich und Labels für alle Pflanzen des Hubs auf einmal."""
        errors: dict[str, str] = {}
        if user_input is not None:
            area, labels = user_input.get("area"), user_input.get("labels") or []
            if area or labels:
                hubs.assign_all(self.hass, self.config_entry, area, labels)
                return self.async_create_entry(data=dict(self.config_entry.options))
            errors["base"] = "nothing_selected"
        area, labels = hubs.common_placement(self.hass, self.config_entry)
        return self.async_show_form(
            step_id="assign",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(_placement_fields()), user_input or {"area": area, "labels": labels}
            ),
            errors=errors,
            description_placeholders={
                "hub": self.config_entry.title, "count": str(len(self.config_entry.subentries)),
            },
        )

    def _finish_species(self) -> ConfigFlowResult:
        """Abschließen und alle Einträge neu laden, denn die Arten gelten für alle."""
        for entry in self.hass.config_entries.async_loaded_entries(DOMAIN):
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_create_entry(data=dict(self.config_entry.options))

    async def async_step_remove_database(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="remove_database", data_schema=vol.Schema({}))
        path = database.database_path(self.hass)
        await self.hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))
        return self._finish_species()

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = hubs.shared_options(self.hass)
        # Übersetzungsschlüssel dürfen keine Großbuchstaben enthalten
        languages = [SYSTEM_LANGUAGE, *(
            code.lower() for code in await self.hass.async_add_executor_job(blueprint.languages)
        )]
        errors: dict[str, str] = {}
        if user_input is not None:
            client_id = (user_input.get(CONF_PLANTBOOK_ID) or "").strip()
            secret = (user_input.get(CONF_PLANTBOOK_SECRET) or "").strip()
            if client_id or secret:
                try:
                    await plantbook.async_token(self.hass, client_id, secret)
                except plantbook.PlantbookError as err:
                    errors["base"] = str(err)
            if not errors:
                data = {
                    CONF_DB_PATH: user_input[CONF_DB_PATH].strip(),
                    CONF_IMAGE_DIR: user_input[CONF_IMAGE_DIR].strip(),
                    CONF_PLANTBOOK_ID: client_id,
                    CONF_PLANTBOOK_SECRET: secret,
                }
                if (language := user_input[CONF_LANGUAGE]) != SYSTEM_LANGUAGE:
                    data[CONF_LANGUAGE] = language
                changed = language != options.get(CONF_LANGUAGE, SYSTEM_LANGUAGE)
                hubs.share_options(self.hass, data)
                if changed:
                    await blueprint.async_update_blueprint(self.hass)
                return self.async_create_entry(data=data)

        schema = vol.Schema({
            vol.Required(CONF_DB_PATH, default=str(custom_db_path(self.hass, options))): str,
            vol.Required(
                CONF_IMAGE_DIR,
                default=options.get(CONF_IMAGE_DIR) or self.hass.config.path("www", "plant-pictures"),
            ): str,
            vol.Required(CONF_LANGUAGE, default=SYSTEM_LANGUAGE): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=languages, mode=selector.SelectSelectorMode.DROPDOWN, translation_key=CONF_LANGUAGE
                )
            ),
            **_access_fields(),
        })
        return self.async_show_form(
            step_id="settings",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or dict(options)),
            errors=errors,
            description_placeholders={"url": "https://open.plantbook.io"},
        )

    async def async_step_add_species(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Grenzwerte einer Art: low1/high1 = Warnung, low2/high2 = kritisch."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not (species := user_input["species"].strip()):
                errors["species"] = "species_required"
            else:
                profile = _read_limits(user_input)
                if not _limits_in_order(profile):
                    errors["base"] = "limits_order"
                else:
                    try:
                        await self.hass.async_add_executor_job(
                            add_or_update_species,
                            custom_db_path(self.hass, hubs.shared_options(self.hass)), species, profile,
                        )
                    except CustomDbError:
                        errors["base"] = "custom_db_unreadable"
                    else:
                        return self._finish_species()

        schema = vol.Schema({vol.Required("species"): str, **_limit_schema()})
        return self.async_show_form(
            step_id="add_species",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
        )
