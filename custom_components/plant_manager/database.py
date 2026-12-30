"""Pflanzendatenbank importieren, die der Nutzer selbst als CSV-Datei heruntergeladen hat.

Die Werte der Datenbank gelten als kritische Grenzen. Die Warngrenzen liegen um einen
einstellbaren Abstand weiter innen und werden erst beim Laden berechnet. So lassen sich
die Abstände später ändern, ohne die Datei noch einmal zu importieren.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.core import HomeAssistant
from homeassistant.util.file import write_utf8_file_atomic

from .const import DOMAIN

DOWNLOAD_URL = "https://github.com/khronimo/MiFloraDB/blob/HEAD/PlantDB_5335_U0.csv"
ACCEPT = ".csv,text/csv"
MAX_BYTES = 30 * 1024 * 1024
NAME_COLUMN = "display_pid"
# Kleinste Lichtmenge am Tag. Die Datenbank nennt nur die Einheit mmol. Dass sie je m² und Tag gilt, passt
# zu den Lux-Werten (siehe evaluate.HOURS_AT_MINIMUM) und zu den Tagessummen der Hersteller-App, siehe
# https://github.com/Olen/homeassistant-plant/issues/52
LIGHT_SUM_COLUMN = "min_light_mmol"
COLUMNS = {"moisture": "soil_moist", "conduct": "soil_ec", "temp": "temp", "light": "light_lux"}

# Abstand der Warnung zur kritischen Grenze: Licht in Prozent der Grenze, sonst in der Einheit
DEFAULT_MARGINS = {"moisture": 5.0, "conduct": 150.0, "temp": 2.0, "light": 20.0}


class DatabaseError(Exception):
    """Die Datei hat nicht den erwarteten Aufbau."""


def database_path(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "imported_species.json"))


def _range(row: dict[str, Any], column: str) -> list[float]:
    low, high = float(row[f"min_{column}"]), float(row[f"max_{column}"])
    if not (math.isfinite(low) and math.isfinite(high) and low < high):
        raise ValueError(column)
    return [low, high]


def _light_sum(row: dict[str, Any]) -> float | None:
    """Freiwilliger Wert, ohne ihn wird aus dem kleinsten Lux-Wert umgerechnet."""
    try:
        value = float(row.get(LIGHT_SUM_COLUMN) or 0)
    except ValueError:
        return None
    return value if math.isfinite(value) and value > 0 else None


def _parse(path: Path) -> tuple[dict[str, Any], list[str]]:
    """Arten und ausgelassene Einträge aus der CSV-Datei lesen."""
    if path.stat().st_size > MAX_BYTES:
        raise DatabaseError("too large")
    species: dict[str, Any] = {}
    skipped: list[str] = []
    needed = {NAME_COLUMN, *(f"{side}_{c}" for c in COLUMNS.values() for side in ("min", "max"))}
    try:
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as file:
            reader = csv.DictReader(file)
            if not needed <= set(reader.fieldnames or []):
                raise DatabaseError("columns")
            for row in reader:
                name = (row[NAME_COLUMN] or "").strip()
                try:
                    if not name:
                        raise ValueError("name")
                    values = {kind: _range(row, column) for kind, column in COLUMNS.items()}
                    if light_sum := _light_sum(row):
                        values["light_sum"] = light_sum
                    species[name] = values
                except (TypeError, ValueError):
                    skipped.append(name or f"#{reader.line_num}")
    except csv.Error as err:
        raise DatabaseError(str(err)) from err
    if not species:
        raise DatabaseError("empty")
    return species, skipped


def import_database(
    hass: HomeAssistant, file_id: str | None, margins: dict[str, float]
) -> tuple[int, list[str]]:
    """Datei übernehmen oder ohne neue Datei nur die Abstände ändern (blockierend)."""
    target = database_path(hass)
    skipped: list[str] = []
    if file_id:
        try:
            with process_uploaded_file(hass, file_id) as path:
                species, skipped = _parse(path)
        except (OSError, ValueError) as err:
            raise DatabaseError(str(err)) from err
    else:
        species = _read(target)["species"]
    target.parent.mkdir(parents=True, exist_ok=True)
    write_utf8_file_atomic(
        str(target), json.dumps({"margins": margins, "species": species}, ensure_ascii=False)
    )
    return len(species), skipped


def _read(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data["species"], dict):
            raise DatabaseError("species")
        data["margins"] = {
            kind: float(data["margins"][kind]) for kind in DEFAULT_MARGINS
        }
    except (OSError, ValueError, KeyError, TypeError) as err:
        raise DatabaseError(str(err)) from err
    return data


def limits(kind: str, low: float, high: float, margin: float) -> dict[str, float]:
    """Kritische Grenzen aus der Datenbank, Warngrenzen weiter innen.

    In engen Bereichen schrumpft der Abstand, sodass mindestens die Hälfte ohne Warnung bleibt.
    """
    inner_low, inner_high = (
        (low * margin / 100, high * margin / 100) if kind == "light" else (margin, margin)
    )
    if (total := inner_low + inner_high) > (allowed := (high - low) / 2):
        inner_low, inner_high = inner_low * allowed / total, inner_high * allowed / total
    low1, high1 = round(low + inner_low, 1), round(high - inner_high, 1)
    return {"low2": low, "low1": low1, "high1": high1, "high2": high, "min": low1, "max": high1}


def light_sum_limits(low: float, margin: float = DEFAULT_MARGINS["light"]) -> dict[str, float]:
    """Kleinste Lichtmenge am Tag als kritische Grenze, die Warnung beginnt um den Abstand darüber."""
    return {"low2": low, "low1": round(low * (1 + margin / 100))}


def load_database(path: Path) -> tuple[dict[str, Any], dict[str, float]] | None:
    """Importierte Arten mit berechneten Grenzen, None ohne Import (blockierend)."""
    if not path.exists():
        return None
    data = _read(path)
    margins = data["margins"]
    try:
        profiles = {
            name: {
                **{kind: limits(kind, *values[kind], margins[kind]) for kind in COLUMNS},
                **({"light_sum": light_sum_limits(values["light_sum"], margins["light"])}
                   if values.get("light_sum") else {}),
            }
            for name, values in data["species"].items()
        }
    except (KeyError, TypeError) as err:
        raise DatabaseError(str(err)) from err
    return profiles, margins
