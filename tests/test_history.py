"""Light, watering and silent sensors with the long-term statistics of Home Assistant."""
from datetime import timedelta

import pytest
from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.config_entries import SOURCE_USER
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.template import Template
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml_dict
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.plant_manager.blueprint import shipped_file

DOMAIN = "plant_manager"
SPECIES = "Epipremnum aureum"


@pytest.fixture
async def hub(hass, species):
    assert await async_setup_component(hass, "http", {})
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"hub_name": "Office"})
    await hass.async_block_till_done()
    return result["result"]


def statistics(hass, entity_id, unit, values):
    """Hourly means, the last one ends with the current hour."""
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0) - timedelta(hours=len(values))
    async_import_statistics(
        hass,
        {"source": "recorder", "statistic_id": entity_id, "name": None, "unit_of_measurement": unit,
         "unit_class": None, "has_sum": False, "mean_type": 1},
        [{"start": start + timedelta(hours=i), "mean": v, "min": v, "max": v} for i, v in enumerate(values)],
    )


def daylight(days):
    """200 lx from 8 to 18, 100 lx as the base value of the sensor, up to now."""
    now = dt_util.now().replace(minute=0, second=0, microsecond=0)
    hours = [dt_util.as_local(dt_util.as_utc(now) - timedelta(hours=i)).hour for i in range(days * 24, 0, -1)]
    return [200.0 if 8 <= hour < 18 else 100.0 for hour in hours]


async def configure(hass, flow, **values):
    return await hass.config_entries.subentries.async_configure(flow["flow_id"], {"image_upload": {}, **values})


async def add_plant(hass, hub, **values):
    flows = hass.config_entries.subentries
    flow = await flows.async_init((hub.entry_id, "plant"), context={"source": SOURCE_USER})
    flow = await flows.async_configure(flow["flow_id"], {})
    result = await configure(hass, flow, hub=hub.entry_id, name="Pothos", **values)
    await reload(hass, hub)
    return result


async def reload(hass, hub):
    await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


def value(hass, kind):
    return hass.states.get(f"sensor.pothos_{kind}")


async def test_history(recorder_mock, hass, hub):
    statistics(hass, "sensor.lux", "lx", daylight(9))
    statistics(hass, "sensor.soil", "%", [12.0] * 60 + [30.0] * 30)
    await get_instance(hass).async_block_till_done()
    hass.states.async_set("sensor.lux", "3")
    hass.states.async_set("sensor.soil", "30", {"unit_of_measurement": "%"})
    await add_plant(
        hass, hub, src_light="sensor.lux", src_moisture="sensor.soil",
        own_limits={"light_sum_low2": 60, "light_sum_low1": 80, "light_high1": 5000},
    )
    light = value(hass, "light")
    assert light.state == "3.0"
    assert light.attributes["light_sum"] == light.attributes["rated_value"] == 67
    assert light.attributes["light_base"] == 100
    assert light.attributes["rated_unit"] == "mmol/m²"
    assert light.attributes["chevron_level"] == -1
    since = light.attributes["level_since"]
    watered = dt_util.parse_datetime(value(hass, "moisture").attributes["last_watered"])
    assert timedelta(hours=29) < dt_util.utcnow() - watered <= timedelta(hours=31)

    await reload(hass, hub)  # nothing gets lost or starts again
    assert value(hass, "light").attributes["level_since"] == since
    assert value(hass, "moisture").attributes["last_watered"] == watered.isoformat()


async def test_forecast(recorder_mock, hass, hub):
    """One point per day, 16 % now: the warning limit of 11 % is five days away."""
    statistics(hass, "sensor.soil", "%", [16 + hours / 24 for hours in range(12 * 24, 0, -1)])
    await get_instance(hass).async_block_till_done()
    hass.states.async_set("sensor.soil", "16", {"unit_of_measurement": "%"})
    await add_plant(hass, hub, src_moisture="sensor.soil", species=SPECIES)
    assert value(hass, "moisture").attributes["water_in_days"] == 5
    hass.states.async_set("sensor.soil", "10", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    assert value(hass, "moisture").attributes["water_in_days"] is None


async def test_new_plant_is_not_rated(recorder_mock, hass, hub):
    hass.states.async_set("sensor.lux", "3")
    await add_plant(hass, hub, src_light="sensor.lux", own_limits={"light_sum_low1": 200})
    assert value(hass, "light").attributes["chevron_level"] == 0
    assert "light_sum" not in value(hass, "light").attributes


async def test_silent_plant(hass, hub, monkeypatch):
    hass.states.async_set("sensor.soil", "5")
    hass.states.async_set("sensor.lux", "50")
    await add_plant(hass, hub, src_light="sensor.lux", src_moisture="sensor.soil", own_limits={"moisture_low1": 11})
    summary = lambda: hass.states.get("sensor.office_needs_water")
    assert summary().state == "1"
    assert summary().attributes["plants"] == ["Pothos"]

    # A frozen clock would also stop the event loop, so only the date moves
    ahead = timedelta()
    clock = dt_util.utcnow
    monkeypatch.setattr(dt_util, "utcnow", lambda: clock() + ahead)

    async def later(**delta):
        nonlocal ahead
        ahead += timedelta(**delta)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()

    last = dt_util.utcnow()
    await later(hours=20)
    hass.states.async_set("sensor.soil", "unavailable")
    await later(hours=3)
    assert "no_data_since" not in value(hass, "light").attributes
    await later(hours=2)
    since = dt_util.parse_datetime(value(hass, "light").attributes["no_data_since"])
    assert abs(since - last) < timedelta(minutes=1)
    assert value(hass, "moisture").attributes["no_data_since"]
    assert summary().state == "0"
    assert summary().attributes["no_data"] == ["Pothos"]
    await reload(hass, hub)
    assert dt_util.parse_datetime(value(hass, "light").attributes["no_data_since"]) == since

    # One sensor is enough, and all values of the plant show it at once
    hass.states.async_set("sensor.lux", "50", force_update=True, timestamp=dt_util.utcnow().timestamp())
    await hass.async_block_till_done()
    assert "no_data_since" not in value(hass, "moisture").attributes


async def test_own_limits(hass, hub):
    result = await add_plant(hass, hub, own_limits={"moisture_low1": 60, "moisture_high1": 50})
    assert result["errors"] == {"base": "limits_order"}
    result = await configure(
        hass, result, hub=hub.entry_id, name="Pothos", species=SPECIES, own_limits={"moisture_high1": 50}
    )
    assert result["type"] == "create_entry"
    await reload(hass, hub)
    attributes = value(hass, "moisture").attributes
    assert attributes["own_limits"] and not value(hass, "temp").attributes["own_limits"]
    assert attributes["limits"] == {"low1": 11, "high1": 50, "min": 11, "max": 50}

    plant = next(iter(hub.subentries.values()))
    flow = await hub.start_subentry_reconfigure_flow(hass, plant.subentry_id) if hasattr(
        hub, "start_subentry_reconfigure_flow"
    ) else await hass.config_entries.subentries.async_init(
        (hub.entry_id, "plant"), context={"source": "reconfigure", "subentry_id": plant.subentry_id}
    )
    assert flow["description_placeholders"]["species_limits"] == "💧 11 – … %"
    # Leaving the fields empty brings back the limits of the species
    await configure(hass, flow, hub=hub.entry_id, name="Pothos", species=SPECIES, own_limits={})
    await reload(hass, hub)
    assert value(hass, "moisture").attributes["limits"] == {"low1": 11, "min": 11}


async def test_old_import_is_reported(hass, hub, species):
    (species / "imported_species.json").write_text(
        '{"margins": {"moisture": 5, "conduct": 150, "temp": 2, "light": 20}, "species":'
        ' {"Test plant": {"moisture": [15, 60], "conduct": [350, 2000], "temp": [10, 32], "light": [1500, 30000]}}}'
    )
    await reload(hass, hub)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "database_outdated")


@pytest.fixture
async def outage(hass, hub):
    """Level of every value in the daily check or the check by hand, the last daily check was a day ago."""
    await add_plant(hass, hub, src_light="sensor.lux", src_moisture="sensor.soil")
    variables = load_yaml_dict(shipped_file("en"))["actions"][0]["variables"]

    def _outage(moisture, light="50", since=None, *, manual=False, setting="once"):
        for metric, state in (("moisture", moisture), ("light", light)):
            entity = value(hass, metric)
            attributes = {**entity.attributes, "source_entity": "sensor.x", "chevron_level": 0}
            attributes.pop("no_data_since", None)  # of the call before
            if since is not None:
                attributes["no_data_since"] = (dt_util.utcnow() - timedelta(hours=since)).isoformat()
            hass.states.async_set(entity.entity_id, state, attributes)
        report = Template(variables["report_missing"], hass).async_render({"missing": setting})
        found = Template(variables["values"], hass).async_render({
            "metrics": ["moisture", "illuminance"], "warn_at": ["moisture_low", "illuminance_low"],
            "only_critical": False, "show_values": "all", "report_missing": report, "manual": manual,
            "date_format": "%d.%m.", "last_check": (dt_util.now() - timedelta(days=1)).isoformat(),
        })
        return sorted(entry["level"] for entry in found)

    return _outage


async def test_silent_plant_is_reported_once(outage):
    assert outage("unknown", "unknown", since=30) == [0, 9]  # silent since 6 hours ago
    assert outage("unknown", "unknown", since=50) == [0, 8]  # the check before has named it
    assert outage("unknown", "unknown", since=50, manual=True) == [0, 9]


async def test_missing_value_before_the_plant_is_silent(outage):
    assert outage("unknown", "unknown") == [8, 8]  # not yet 24 hours, for example after a restart
    assert outage("unknown", "unknown", manual=True) == [9, 9]
    assert outage("unknown") == [0, 9]  # a single sensor is named right away


@pytest.mark.parametrize(("setting", "daily", "by_hand"), [
    ("once", 8, 9), ("daily", 9, 9), ("never", 0, 0),
    (True, 9, 9), (False, 0, 0),  # the switch up to 2.0.0
])
async def test_how_often_an_outage_is_reported(outage, setting, daily, by_hand):
    assert outage("unknown", "unknown", since=50, setting=setting) == [0, daily]
    assert outage("unknown", "unknown", since=50, setting=setting, manual=True) == [0, by_hand]
    assert outage("unknown", setting=setting) == [0, 0 if daily == 0 else 9]


def test_missing_values_are_reported_daily_by_default():
    content = load_yaml_dict(shipped_file("en"))["blueprint"]["input"]["content"]["input"]
    assert content["report_missing"]["default"] == "daily"
