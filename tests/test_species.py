"""Own species win over imported ones, and settings apply to all hubs."""
import json

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.setup import async_setup_component

DOMAIN = "plant_manager"
SPECIES = "Inventa exemplaris"


@pytest.fixture
async def files(hass, tmp_path):
    """The default file with an own species, stored below the test folder."""
    hass.config.config_dir = str(tmp_path)
    folder = tmp_path / DOMAIN
    folder.mkdir()
    (folder / "custom_profiles.json").write_text(
        json.dumps({"profiles": {SPECIES: {"moisture": {"low1": 11}}}})
    )
    assert await async_setup_component(hass, "http", {})
    return folder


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
    origins = hass.data[DOMAIN]["profiles"]["origins"]
    assert origins[SPECIES] == "own"
    assert origins["Epipremnum aureum"] == "built_in"
    assert origins.keys() == hass.data[DOMAIN]["profiles"]["profiles"].keys()
