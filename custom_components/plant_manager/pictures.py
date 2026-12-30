"""Hochgeladene Bilder: Ablage in der Bild-Ablage von Home Assistant (image_upload).

Dort liegen auch die Bilder von Personen und Bereichen. Gelöscht werden nur Bilder,
die über den Pflanzendialog hochgeladen wurden, nie Dateien des Nutzers.
"""
from __future__ import annotations

from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import quote

from aiohttp.web_request import FileField
from multidict import CIMultiDict, CIMultiDictProxy
from PIL import Image, ImageOps

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.components.image_upload import DOMAIN as IMAGE_DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.collection import ItemNotFound
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from .const import DOMAIN

ACCEPT = "image/jpeg,image/png,image/webp,image/gif"
URL_PREFIX = "/api/image/serve/"
MAX_EDGE = 1024  # Pixel eines Ausschnitts, die Karte zeigt höchstens 512
MAX_EDGE_FULL = 2048  # ganzes Bild, daraus entstehen auch spätere Ausschnitte


class PictureError(Exception):
    """Die Datei ist kein lesbares Bild."""


def is_uploaded(path: str | None) -> bool:
    return bool(path) and path.startswith(URL_PREFIX)


def _picture_id(path: str) -> str:
    return path.removeprefix(URL_PREFIX).partition("/")[0]


def _source(hass: HomeAssistant, path: str) -> tuple[str, Path] | None:
    """Adresse und Datei eines Bilds, None wenn es keine Bilddatei von Home Assistant ist."""
    if is_uploaded(path):
        picture_id = _picture_id(path)
        store = hass.data[IMAGE_DOMAIN]
        return (f"{URL_PREFIX}{picture_id}/original", store.image_dir / picture_id / "original") if picture_id in store.data else None
    folder = Path(hass.config.path("www")).resolve()
    for start in (f"{hass.config.path('www')}/", "/config/www/", "/local/"):
        if path.startswith(start):
            file = (folder / path.removeprefix(start).partition("?")[0]).resolve()
            if file.is_relative_to(folder) and file.is_file():
                return "/local/" + quote(str(file.relative_to(folder))), file
    return None


def preview_url(hass: HomeAssistant, path: str) -> str | None:
    """Adresse für die Vorschau im Dialog."""
    source = _source(hass, path)
    return source[0] if source else None


def _cut(picture: Image.Image, crop: dict[str, float]) -> Image.Image:
    """Quadrat ausschneiden, das der Nutzer im Dialog gewählt hat."""
    width, height = picture.size
    side = max(1, round(crop["size"] * min(width, height)))
    left = min(round(crop["x"] * width), width - side)
    top = min(round(crop["y"] * height), height - side)
    return picture.crop((left, top, left + side, top + side))


def _prepare_upload(hass: HomeAssistant, file_id: str) -> tuple[bytes, str]:
    try:
        with process_uploaded_file(hass, file_id) as path:
            return _prepare(path)
    except ValueError as err:  # Datei nicht mehr da
        raise PictureError(str(err)) from err


def _prepare_crop(hass: HomeAssistant, path: str, crop: dict[str, float]) -> tuple[bytes, str]:
    if not (source := _source(hass, path)):
        raise PictureError(path)
    return _prepare(source[1], crop)


def _prepare(path: Path, crop: dict[str, float] | None = None) -> tuple[bytes, str]:
    """Drehen, zuschneiden, verkleinern und ohne Metadaten (auch Standort) neu speichern."""
    try:
        with Image.open(path) as source:
            picture = ImageOps.exif_transpose(source)
            if crop:
                picture = _cut(picture, crop)
            edge = MAX_EDGE if crop else MAX_EDGE_FULL
            picture.thumbnail((edge, edge))
            alpha = picture.has_transparency_data
            picture = picture.convert("RGBA" if alpha else "RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as err:
        raise PictureError(str(err)) from err
    # In ein leeres Bild kopieren, damit keine Metadaten des Originals mitkommen
    clean = Image.new(picture.mode, picture.size)
    clean.paste(picture)
    target = BytesIO()
    if alpha:
        clean.save(target, "PNG", optimize=True)
        return target.getvalue(), "png"
    clean.save(target, "JPEG", quality=88, optimize=True)
    return target.getvalue(), "jpeg"


class PictureStore:
    """Merkt sich, welche Bilder von hier stammen, und räumt nicht mehr benutzte weg."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, list[str]]] = Store(hass, 1, f"{DOMAIN}.pictures")
        self._own: set[str] = set()
        self._new: set[str] = set()  # hochgeladen, Pflanze wird gerade gespeichert

    async def async_load(self) -> None:
        self._own = set((await self._store.async_load() or {}).get("own", []))

    async def _async_save(self) -> None:
        await self._store.async_save({"own": sorted(self._own)})

    async def async_add(self, file_id: str, name: str) -> str:
        """Hochgeladene Datei übernehmen und die Adresse des Bildes zurückgeben."""
        return await self._async_store(name, _prepare_upload, file_id)

    async def async_crop(self, path: str, crop: dict[str, float], name: str) -> str:
        """Ausschnitt als eigenes Bild ablegen, das Original bleibt unverändert."""
        return await self._async_store(name, _prepare_crop, path, crop)

    async def _async_store(self, name: str, prepare: Callable, *args: Any) -> str:
        content, kind = await self._hass.async_add_executor_job(prepare, self._hass, *args)
        item = await self._hass.data[IMAGE_DOMAIN].async_create_item({
            "file": FileField(
                "file", f"{slugify(name) or 'plant'}.{kind}", BytesIO(content), f"image/{kind}",
                CIMultiDictProxy(CIMultiDict()),
            )
        })
        self._own.add(item["id"])
        self._new.add(item["id"])
        await self._async_save()
        return f"{URL_PREFIX}{item['id']}/512x512"

    async def async_release(self, paths: list[str]) -> None:
        """Dialog verworfen oder anderes Bild gewählt: Diese Bilder gehören zu keiner Eingabe mehr."""
        self._new -= {_picture_id(path) for path in paths}
        await self.async_cleanup()

    async def async_cleanup(self) -> None:
        """Eigene Bilder löschen, die keine Pflanze mehr benutzt."""
        used = {
            _picture_id(path)
            for entry in self._hass.config_entries.async_entries(DOMAIN, include_ignore=False)
            for plant in entry.subentries.values()
            for key in ("image_path", "image_full")
            if is_uploaded(path := plant.data.get(key))
        }
        self._new -= used
        unused = self._own - used - self._new
        if not unused:
            return
        self._own -= unused
        for picture_id in unused:
            try:
                await self._hass.data[IMAGE_DOMAIN].async_delete_item(picture_id)
            except (ItemNotFound, FileNotFoundError):
                pass  # wurde schon in Home Assistant gelöscht
        await self._async_save()
