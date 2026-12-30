"""Own species win over imported ones, and settings apply to all hubs."""
import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

DOMAIN = "plant_manager"
SPECIES = "Epipremnum aureum"


@pytest.fixture
async def files(hass, species):
    assert await async_setup_component(hass, "http", {})
    return species


async def add_hub(hass, name):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"hub_name": name})
    await hass.async_block_till_done()
    return result["result"]


async def use_file(hass, hub, path):
    flow = await hass.config_entries.options.async_init(hub.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "settings"})
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"custom_db_path": str(path), "image_base_dir": "/config/www/plant-pictures"}
    )
    await hass.async_block_till_done()


def known(hass):
    return SPECIES in hass.data[DOMAIN]["profiles"]["profiles"]


async def test_other_file_hides_own_species(hass, files):
    hub = await add_hub(hass, "Office")
    assert known(hass)
    await use_file(hass, hub, files / "new.json")
    assert not known(hass)


async def test_settings_apply_to_all_hubs(hass, files):
    first = await add_hub(hass, "Office")
    second = await add_hub(hass, "Kitchen")
    await use_file(hass, second, files / "new.json")
    assert not known(hass)
    for hub in (first, await add_hub(hass, "Bath"), second):
        await hass.config_entries.async_reload(hub.entry_id)
        assert not known(hass)
    await hass.config_entries.async_remove(second.entry_id)
    await hass.config_entries.async_reload(first.entry_id)
    assert not known(hass)


async def test_origin(hass, files):
    await add_hub(hass, "Office")
    assert hass.data[DOMAIN]["profiles"]["origins"] == {SPECIES: "own"}
    assert hass.data[DOMAIN]["profiles"]["meta"] == {"battery_warn": 10}


async def add_plant(hass, hub, **values):
    flows = hass.config_entries.subentries
    flow = await flows.async_init((hub.entry_id, "plant"), context={"source": SOURCE_USER})
    flow = await flows.async_configure(flow["flow_id"], {})
    result = await flows.async_configure(
        flow["flow_id"], {"hub": hub.entry_id, "image_upload": {}, **values}
    )
    await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done()
    return result


async def test_plants_without_limits_are_reported(hass, files):
    def report():
        return ir.async_get(hass).async_get_issue(DOMAIN, "limits_missing")

    hub = await add_hub(hass, "Office")
    assert (await add_plant(hass, hub, name="Later"))["type"] == "create_entry"
    assert (await add_plant(hass, hub, name="Pothos", species=SPECIES))["type"] == "create_entry"
    result = await add_plant(hass, hub, name="Fern", species="Unknown species")
    assert result["errors"] == {"species": "species_unknown"}
    assert report() is None  # a species left out on purpose is no problem

    await use_file(hass, hub, files / "new.json")
    await hass.config_entries.async_reload(hub.entry_id)
    assert report().translation_placeholders == {"plants": f"Pothos ({SPECIES})"}
    assert hass.states.get("sensor.pothos_moisture").attributes["limits"] == {}
    assert hass.states.get("sensor.pothos_battery").attributes["limits"]["low1"] == 10.0

    await hass.config_entries.async_remove(hub.entry_id)
    await hass.async_block_till_done()
    assert report() is None
