"""Room and labels of the plant devices, set in the dialogs of the plant and of the hub."""
import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import area_registry as ar, device_registry as dr, label_registry as lr
from homeassistant.setup import async_setup_component

from custom_components.plant_manager.hubs import plant_device

from test_first_start import add_hub

PLANT = {"image_upload": {}, "src_moisture": "sensor.x"}


@pytest.fixture
async def rooms(hass, species):
    assert await async_setup_component(hass, "http", {})
    areas, labels = ar.async_get(hass), lr.async_get(hass)
    return {
        **{name: areas.async_create(name).id for name in ("Kitchen", "Bath")},
        **{name: labels.async_create(name).label_id for name in ("Plants", "Winter")},
    }


def suggested(result):
    return {
        str(key): (key.description or {}).get("suggested_value")
        for key in result["data_schema"].schema if str(key) in ("area", "labels")
    }


async def open_dialog(hass, hub, device_id=None):
    flow = hass.config_entries.subentries
    result = await flow.async_init((hub.entry_id, "plant"), context={"source": SOURCE_USER})
    return await flow.async_configure(result["flow_id"], {"source_device": device_id} if device_id else {})


async def add_plant(hass, hub, target=None, **values):
    result = await open_dialog(hass, hub)
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**PLANT, "hub": (target or hub).entry_id, **values}
    )
    await hass.config_entries.async_reload((target or hub).entry_id)
    await hass.async_block_till_done()
    return device(hass, target or hub, values["name"])


def device(hass, hub, name):
    plant = next(plant for plant in hub.subentries.values() if plant.title == name)
    return plant_device(hass, hub, plant.unique_id)


async def edit(hass, hub, name, values=None):
    plant = next(plant for plant in hub.subentries.values() if plant.title == name)
    result = await hass.config_entries.subentries.async_init(
        (hub.entry_id, "plant"), context={"source": SOURCE_RECONFIGURE, "subentry_id": plant.subentry_id}
    )
    if values is None:
        return result
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**PLANT, "hub": hub.entry_id, "name": name, **values}
    )
    await hass.async_block_till_done()
    return result


async def test_new_plant(hass, rooms):
    hub, other = await add_hub(hass, "One"), await add_hub(hass, "Two")
    fern = await add_plant(hass, hub, name="Fern", area=rooms["Kitchen"], labels=[rooms["Plants"]])
    assert (fern.area_id, fern.labels) == (rooms["Kitchen"], {rooms["Plants"]})
    # Also when it goes to another hub, there without a room
    moss = await add_plant(hass, hub, other, name="Moss", labels=[rooms["Winter"]])
    assert (moss.area_id, moss.labels) == (None, {rooms["Winter"]})


async def test_suggestions(hass, rooms):
    hub = await add_hub(hass, "One")
    assert suggested(await open_dialog(hass, hub)) == {"area": None, "labels": []}
    await add_plant(hass, hub, name="Fern", area=rooms["Kitchen"], labels=[rooms["Plants"], rooms["Winter"]])
    await add_plant(hass, hub, name="Moss", area=rooms["Kitchen"], labels=[rooms["Plants"]])
    assert suggested(await open_dialog(hass, hub)) == {"area": rooms["Kitchen"], "labels": [rooms["Plants"]]}
    # The room of the sensor is more precise than the one of the hub
    sensor = dr.async_get(hass).async_get_or_create(config_entry_id=hub.entry_id, identifiers={("test", "1")})
    dr.async_get(hass).async_update_device(sensor.id, area_id=rooms["Bath"])
    assert suggested(await open_dialog(hass, hub, sensor.id))["area"] == rooms["Bath"]
    # Different rooms: none is suggested
    await add_plant(hass, hub, name="Ivy", area=rooms["Bath"])
    assert suggested(await open_dialog(hass, hub)) == {"area": None, "labels": []}


async def test_edit(hass, rooms):
    hub = await add_hub(hass, "One")
    fern = await add_plant(hass, hub, name="Fern", area=rooms["Kitchen"])
    # Changed at the device: stays after a restart, and the dialog shows it
    dr.async_get(hass).async_update_device(fern.id, area_id=rooms["Bath"], labels={rooms["Winter"]})
    await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done()
    assert device(hass, hub, "Fern").area_id == rooms["Bath"]
    assert suggested(await edit(hass, hub, "Fern")) == {"area": rooms["Bath"], "labels": [rooms["Winter"]]}
    await edit(hass, hub, "Fern", {"labels": [rooms["Plants"]]})
    fern = device(hass, hub, "Fern")
    assert (fern.area_id, fern.labels) == (None, {rooms["Plants"]})


async def test_edit_and_move(hass, rooms):
    hub, other = await add_hub(hass, "One"), await add_hub(hass, "Two")
    await add_plant(hass, hub, name="Fern", area=rooms["Kitchen"])
    result = await edit(
        hass, hub, "Fern", {"hub": other.entry_id, "area": rooms["Bath"], "labels": [rooms["Plants"]]}
    )
    assert result["reason"] == "plant_moved"
    fern = device(hass, other, "Fern")
    assert (fern.area_id, fern.labels) == (rooms["Bath"], {rooms["Plants"]})


async def test_whole_hub(hass, rooms):
    hub, other = await add_hub(hass, "One"), await add_hub(hass, "Two")
    await add_plant(hass, hub, name="Fern", area=rooms["Kitchen"], labels=[rooms["Winter"]])
    await add_plant(hass, hub, name="Moss")
    await add_plant(hass, other, name="Ivy")
    flow = hass.config_entries.options

    async def assign(values):
        result = await flow.async_init(hub.entry_id)
        assert result["menu_options"][0] == "assign"
        result = await flow.async_configure(result["flow_id"], {"next_step_id": "assign"})
        assert result["description_placeholders"] == {"hub": "One", "count": "2"}
        return await flow.async_configure(result["flow_id"], values)

    def state():
        return [(d.area_id, d.labels) for d in (device(hass, hub, "Fern"), device(hass, hub, "Moss"))]

    assert (await assign({}))["errors"] == {"base": "nothing_selected"}
    result = await assign({"labels": [rooms["Plants"]]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert state() == [(rooms["Kitchen"], {rooms["Winter"], rooms["Plants"]}), (None, {rooms["Plants"]})]
    await assign({"area": rooms["Bath"]})
    assert state() == [
        (rooms["Bath"], {rooms["Winter"], rooms["Plants"]}), (rooms["Bath"], {rooms["Plants"]})
    ]
    ivy = device(hass, other, "Ivy")
    assert (ivy.area_id, ivy.labels) == (None, set())


async def test_empty_hub_has_no_assignment(hass, rooms):
    hub = await add_hub(hass, "One")
    result = await hass.config_entries.options.async_init(hub.entry_id)
    assert "assign" not in result["menu_options"]
