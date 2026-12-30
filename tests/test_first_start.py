"""Adding plants must work at any time, also while there is no hub yet or no hub any more."""
import pytest
from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY, SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

DOMAIN = "plant_manager"
SPECIES = "Epipremnum aureum"


@pytest.fixture
async def sensor(hass, species):
    """A plant sensor of another integration that does not belong to a plant yet."""
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("test", "1")}, name="Sensor 1"
    )
    for kind in ("moisture", "conductivity", "temperature", "illuminance", "battery"):
        er.async_get(hass).async_get_or_create(
            "sensor", "test", kind, config_entry=entry, device_id=device.id, original_device_class=kind
        )
    assert await async_setup_component(hass, "http", {})
    return device


async def add_hub(hass, name):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"hub_name": name})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return result["result"]


async def discover(hass, device):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_INTEGRATION_DISCOVERY}, data={"device_id": device.id}
    )


def hub_default(result):
    return next(key.default() for key in result["data_schema"].schema if key == "hub")


def plants(entry):
    return [plant.title for plant in entry.subentries.values()]


async def open_without_hub(hass, sensor):
    """Suggestions stay when the last hub is deleted."""
    hub = await add_hub(hass, "Old")
    flow = await discover(hass, sensor)
    await hass.config_entries.async_remove(hub.entry_id)
    await hass.async_block_till_done()
    # Same call as opening the dialog in the browser
    return await hass.config_entries.flow.async_configure(flow["flow_id"])


async def test_suggestion_without_hub(hass, sensor):
    result = await open_without_hub(hass, sensor)
    assert result["step_id"] == "plant"
    assert hub_default(result) == "new_hub"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"hub": "new_hub", "name": "Fern", "species": SPECIES, "image_upload": {}}
    )
    assert (result["step_id"], result["errors"]) == ("hub", {})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"hub_name": "Office"})
    assert result["reason"] == "plant_added"
    await hass.async_block_till_done()
    (hub,) = hass.config_entries.async_entries(DOMAIN)
    assert (hub.title, plants(hub)) == ("Office", ["Fern"])


async def test_hub_added_after_the_suggestion(hass, sensor):
    result = await open_without_hub(hass, sensor)
    hub = await add_hub(hass, "Office")
    result = await hass.config_entries.flow.async_configure(result["flow_id"])
    assert hub_default(result) == hub.entry_id
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"hub": hub.entry_id, "name": "Fern", "species": SPECIES, "image_upload": {}}
    )
    assert result["reason"] == "plant_added"
    assert plants(hub) == ["Fern"]


async def test_hub_deleted_while_the_dialog_is_open(hass, sensor):
    hub = await add_hub(hass, "Office")
    result = await discover(hass, sensor)
    await hass.config_entries.async_remove(hub.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"hub": hub.entry_id, "name": "Fern", "species": SPECIES, "image_upload": {}}
    )
    assert (result["step_id"], result.get("errors")) == ("hub", {})


async def test_first_hub_then_plant(hass, sensor):
    hub = await add_hub(hass, "Office")
    result = await hass.config_entries.subentries.async_init(
        (hub.entry_id, "plant"), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"source_device": sensor.id}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"hub": hub.entry_id, "name": "Fern", "species": SPECIES, "image_upload": {}}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert plants(hub) == ["Fern"]


async def test_rename_keeps_entity_ids(hass, sensor):
    hub = await add_hub(hass, "Office")
    result = await discover(hass, sensor)
    plant = {"hub": hub.entry_id, "name": "Pothos left", "species": SPECIES, "image_upload": {}}
    await hass.config_entries.flow.async_configure(result["flow_id"], plant)
    await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done()

    def ids():
        entries = er.async_entries_for_config_entry(er.async_get(hass), hub.entry_id)
        return sorted(entry.entity_id for entry in entries)

    before = ids()
    assert len(before) == 6  # five values and the summary of the hub
    assert "sensor.pothos_left_moisture" in before

    (subentry,) = hub.subentries.values()
    result = await hass.config_entries.subentries.async_init(
        (hub.entry_id, "plant"),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**plant, "name": "Pothos right"}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done()
    assert plants(hub) == ["Pothos right"]
    assert ids() == before


async def test_page_can_ask_for_the_version(hass, sensor, hass_ws_client):
    await add_hub(hass, "Office")
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "plant_manager/version"})
    version = (await async_get_integration(hass, DOMAIN)).version
    assert (await client.receive_json())["result"] == {"version": str(version)}
