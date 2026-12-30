"""Messwerte bewerten: Grenzwerte zusammenführen, Lichtmenge und letztes Gießen aus dem Verlauf lesen.

Nur Rechnungen ohne Home Assistant. Ein Verlauf ist {Beginn der Stunde (UTC-Zeitstempel): Mittelwert}.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from datetime import datetime, tzinfo
from typing import Any

HOUR = 3600
DAY = 24 * HOUR

# Lux -> Photonen (µmol/m²/s) bei Sonnenlicht, Faktor aus
# https://github.com/Olen/homeassistant-plant/blob/main/DLI.md (LED: etwa 0,014 bis 0,020)
PPFD_PER_LUX = 0.0185
# Eine Stunde mit 1 lx in mmol/m²
SUM_PER_LUX_HOUR = PPFD_PER_LUX * HOUR / 1000
# Arten, die nur einen kleinsten Lux-Wert kennen: So viele Stunden am Tag soll er erreicht werden.
# Damit entspricht 1 lx rund 1 mmol/m² am Tag, wie im Mittel der Arten in MiFloraDB.
HOURS_AT_MINIMUM = 15

LIGHT_DAYS = 7  # so viele volle Tage gehen in den Schnitt ein
LIGHT_MIN_DAYS = 3  # vorher keine Bewertung
DAY_MIN_HOURS = 18  # Tage mit größeren Lücken zählen nicht

# Gegossen: Die Feuchte steigt über den höchsten Wert der letzten 24 Stunden, um mindestens so viele
# Prozentpunkte und für mindestens zwei Stunden. Tägliche Schwankungen und Aussetzer bleiben darunter.
WATERED_RISE = 5
WATERED_WINDOW = DAY

LEVELS = ("low1", "low2", "high1", "high2")


# ---------- Grenzwerte ----------
def explicit(limits: Mapping[str, Any] | None) -> dict[str, float]:
    """Vier Grenzen. Arten, die nur min und max kennen, sind 20 % außerhalb davon kritisch."""
    limits = limits or {}
    found = {level: limits[level] for level in LEVELS if limits.get(level) is not None}
    if not found and limits.get("min") is not None and limits.get("max") is not None:
        low, high = limits["min"], limits["max"]
        found = {"low1": low, "low2": low * 0.8, "high1": high, "high2": high * 1.2}
    return found


def with_own(limits: Mapping[str, float], own: Mapping[str, float] | None) -> dict[str, float]:
    """Eigene Grenzen der Pflanze ersetzen die der Art, einzeln.

    Die jeweils andere Grenze derselben Seite rückt mit, damit kritisch nie vor der Warnung liegt.
    """
    own = {level: value for level, value in (own or {}).items() if value is not None}
    merged = {**limits, **own}
    for warn, critical, outer in (("low1", "low2", min), ("high1", "high2", max)):
        if warn in merged and critical in merged:
            if critical not in own:
                merged[critical] = outer(merged[critical], merged[warn])
            elif warn not in own:
                merged[warn] = (max if outer is min else min)(merged[critical], merged[warn])
    return merged


def plant_limits(
    profile: Mapping[str, Any], own: Mapping[str, Any] | None, kind: str
) -> dict[str, float]:
    """Gültige Grenzen einer Pflanze für einen Messwert.

    Beim Licht gilt „zu dunkel“ für die Lichtmenge am Tag (mmol/m²), „zu hell“ für die Helligkeit (lx).
    """
    own = own or {}
    if kind != "light":
        return with_own(explicit(profile.get(kind)), own.get(kind))
    lux = explicit(profile.get("light"))
    dark = explicit(profile.get("light_sum")) or {
        level: round(value * SUM_PER_LUX_HOUR * HOURS_AT_MINIMUM)
        for level, value in lux.items() if level in ("low1", "low2")
    }
    bright = {level: value for level, value in lux.items() if level in ("high1", "high2")}
    return {**with_own(dark, own.get("light_sum")), **with_own(bright, own.get("light"))}


def in_order(limits: Mapping[str, float]) -> bool:
    """Kritisch, Warnung, Warnung, kritisch: jede Grenze höchstens so groß wie die nächste."""
    values = [limits[level] for level in ("low2", "low1", "high1", "high2") if level in limits]
    return values == sorted(values)


def chevron(value: float | None, limits: Mapping[str, float]) -> int:
    """-2 und 2 sind kritisch, -1 und 1 eine Warnung, 0 ist in Ordnung oder nicht bewertet."""
    if value is None:
        return 0
    if "low2" in limits and value < limits["low2"]:
        return -2
    if "low1" in limits and value < limits["low1"]:
        return -1
    if "high2" in limits and value > limits["high2"]:
        return 2
    if "high1" in limits and value > limits["high1"]:
        return 1
    return 0


# ---------- Licht ----------
def light(hours: Mapping[float, float], now: datetime, zone: tzinfo) -> dict[str, float]:
    """Lichtmenge je Tag im Schnitt der letzten vollen Tage und hellste Stunde der letzten 24 Stunden.

    Gemittelt wird je Uhrzeit und dann über den Tag summiert. Eine Stunde ohne Messwert bekommt so
    den Schnitt der anderen Tage und zählt nicht als dunkel.

    Viele Pflanzensensoren melden auch im Dunkeln Licht. Die dunkelste Uhrzeit gilt deshalb als
    Grundwert und wird abgezogen. Sie kommt aus dem Schnitt der Tage, damit ein einzelner Ausreißer
    oder eine fehlende Nacht den Grundwert nicht verschiebt.
    """
    today = now.astimezone(zone).date()
    days: dict[Any, dict[int, float]] = defaultdict(dict)
    for start, value in hours.items():
        local = datetime.fromtimestamp(start, zone)
        if 0 < (today - local.date()).days <= LIGHT_DAYS:
            days[local.date()][local.hour] = value
    full = [day for day in days.values() if len(day) >= DAY_MIN_HOURS]
    result: dict[str, float] = {}
    if len(full) >= LIGHT_MIN_DAYS:
        by_hour = [[day[hour] for day in full if hour in day] for hour in range(24)]
        if all(by_hour):
            profile = [sum(values) / len(values) for values in by_hour]
            base = min(profile)
            result["sum"] = round(sum(value - base for value in profile) * SUM_PER_LUX_HOUR)
            result["base"] = round(base)
            result["days"] = len(full)
            # „Zu hell“ erst zusammen mit „zu dunkel“ bewerten, damit neue Pflanzen Zeit bekommen
            recent = [value for start, value in hours.items() if start >= now.timestamp() - DAY - HOUR]
            if recent:
                result["peak"] = round(max(recent))
    return result


def light_level(rated: Mapping[str, float], limits: Mapping[str, float]) -> int:
    """Zu dunkel geht vor, denn beides zugleich gibt es bei stimmigen Grenzen kaum."""
    dark = {level: limits[level] for level in ("low1", "low2") if level in limits}
    bright = {level: limits[level] for level in ("high1", "high2") if level in limits}
    return chevron(rated.get("sum"), dark) or chevron(rated.get("peak"), bright)


# ---------- Gießen ----------
def last_watered(hours: Mapping[float, float]) -> float | None:
    """Beginn der Stunde, in der die Bodenfeuchte zuletzt deutlich gestiegen ist."""
    rows = sorted(hours.items())
    found: float | None = None
    for index in range(1, len(rows) - 1):
        start, value = rows[index]
        if found is not None and start < found + WATERED_WINDOW:
            continue
        before = [v for s, v in rows[max(0, index - 24):index] if s >= start - WATERED_WINDOW]
        # Nach einer Funkpause zählt der letzte bekannte Wert davor
        highest = max(before or [rows[index - 1][1]])
        if min(value, rows[index + 1][1]) - highest >= WATERED_RISE:
            found = start
    return found
