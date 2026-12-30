"""The first setup asks for plant data before the first hub."""
import pytest
from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY, SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

DOMAIN = "plant_manager"
TOKEN_URL = "https://open.plantbook.io/api/v1/token/"
CSV = (
    "display_pid,min_soil_moist,max_soil_moist,min_soil_ec,max_soil_ec,min_temp,max_temp,"
    "min_light_lux,max_light_lux,min_light_mmol\n"
    "Inventa prima,20,60,300,2000,10,32,1000,20000,3000\n"
    "Inventa secunda,x,60,300,2000,10,32,1000,20000,3000\n"
)
MARGINS = {"margin_moisture": 5, "margin_conduct": 150, "margin_temp": 2, "margin_light": 20}
ACCESS = {"plantbook_client_id": "id", "plantbook_client_secret": "invented"}


@pytest.fixture(autouse=True)
async def empty(hass, tmp_path):
    """A fresh Home Assistant without any species."""
    hass.config.config_dir = str(tmp_path)
    assert await async_setup_component(hass, "http", {})
    return tmp_path


async def start(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})


async def step(hass, flow, data):
    return await hass.config_entries.flow.async_configure(flow["flow_id"], data)


async def choose(hass, flow, option):
    return await step(hass, flow, {"next_step_id": option})


async def upload(hass, hass_client, text):
    """Real upload, like the browser does it while the integration is not set up yet."""
    client = await hass_client()
    hass.http.app.router._frozen = False  # the test server forbids what the real one allows
    response = await client.post("/api/file_upload", data={"file": text.encode()})
    assert response.status == 200
    return (await response.json())["file_id"]


async def first_hub(hass, flow):
    result = await step(hass, flow, {"hub_name": "Office"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return result["result"]


async def test_without_plant_data(hass):
    flow = await start(hass)
    assert (flow["type"], flow["step_id"]) == (FlowResultType.MENU, "start")
    flow = await choose(hass, flow, "skip_data")
    assert flow["step_id"] == "user"
    await first_hub(hass, flow)
    assert (await start(hass))["step_id"] == "user"  # no question for the second hub


async def test_import_before_the_first_hub(hass, hass_client):
    flow = await choose(hass, await start(hass), "import_database")
    flow = await step(hass, flow, {"database_file": await upload(hass, hass_client, "a,b\n1,2\n"), **MARGINS})
    assert flow["errors"] == {"database_file": "database_invalid"}
    flow = await step(hass, flow, {"database_file": await upload(hass, hass_client, CSV), **MARGINS})
    assert flow["step_id"] == "import_done"
    assert flow["description_placeholders"]["count"] == "1"
    assert flow["description_placeholders"]["skipped"] == "1 (Inventa secunda)"
    flow = await step(hass, flow, {})
    assert flow["step_id"] == "user"
    hub = await first_hub(hass, flow)
    assert hub.state is ConfigEntryState.LOADED
    plant = await hass.config_entries.subentries.async_init((hub.entry_id, "plant"), context={"source": SOURCE_USER})
    plant = await hass.config_entries.subentries.async_configure(plant["flow_id"], {})
    species = next(field for key, field in plant["data_schema"].schema.items() if key == "species")
    assert species.config["options"] == ["Inventa prima"]


async def test_back_without_a_file_or_access(hass):
    flow = await choose(hass, await start(hass), "import_database")
    flow = await step(hass, flow, MARGINS)
    assert flow["step_id"] == "start"
    flow = await choose(hass, flow, "plantbook_access")
    flow = await step(hass, flow, {})
    assert flow["step_id"] == "start"
    await first_hub(hass, await choose(hass, flow, "skip_data"))


async def test_cancelled_after_the_import(hass, hass_client):
    flow = await choose(hass, await start(hass), "import_database")
    flow = await step(hass, flow, {"database_file": await upload(hass, hass_client, CSV), **MARGINS})
    hass.config_entries.flow.async_abort(flow["flow_id"])
    flow = await start(hass)
    assert flow["step_id"] == "user"
    await first_hub(hass, flow)
    assert "Inventa prima" in hass.data[DOMAIN]["profiles"]["profiles"]


async def test_open_plantbook(hass, aioclient_mock):
    aioclient_mock.post(TOKEN_URL, status=401)
    flow = await choose(hass, await start(hass), "plantbook_access")
    flow = await step(hass, flow, ACCESS)
    assert flow["errors"] == {"base": "plantbook_auth"}
    aioclient_mock.clear_requests()
    aioclient_mock.post(TOKEN_URL, json={"access_token": "x"})
    flow = await step(hass, flow, ACCESS)
    assert flow["step_id"] == "user"
    hub = await first_hub(hass, flow)
    assert dict(hub.options) == ACCESS
    assert f"{DOMAIN}_first_options" not in hass.data


async def test_cancelled_access_is_forgotten(hass, aioclient_mock):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "x"})
    flow = await step(hass, await choose(hass, await start(hass), "plantbook_access"), ACCESS)
    hass.config_entries.flow.async_abort(flow["flow_id"])
    hub = await first_hub(hass, await choose(hass, await start(hass), "skip_data"))
    assert dict(hub.options) == {}


@pytest.fixture
async def suggestion(hass):
    """Open suggestion after the last hub was deleted, still without species."""
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=other.entry_id, identifiers={("test", "1")}, name="Sensor 1"
    )
    hub = await first_hub(hass, await choose(hass, await start(hass), "skip_data"))
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_INTEGRATION_DISCOVERY}, data={"device_id": device.id}
    )
    assert flow["step_id"] == "plant"
    await hass.config_entries.async_remove(hub.entry_id)
    await hass.async_block_till_done()
    return await step(hass, flow, None)  # opened in the browser


async def test_suggestion_with_import(hass, hass_client, suggestion):
    assert suggestion["step_id"] == "start"
    flow = await choose(hass, suggestion, "import_database")
    flow = await step(hass, flow, {"database_file": await upload(hass, hass_client, CSV), **MARGINS})
    flow = await step(hass, flow, {})
    assert flow["step_id"] == "plant"
    plant = {"hub": "new_hub", "name": "Fern", "species": "Inventa prima", "image_upload": {}}
    flow = await step(hass, flow, plant)
    assert flow["step_id"] == "hub"
    flow = await step(hass, flow, {"hub_name": "Office"})
    assert flow["reason"] == "plant_added"
    await hass.async_block_till_done()


async def test_suggestion_with_open_plantbook(hass, aioclient_mock, suggestion):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "x"})
    aioclient_mock.get(
        "https://open.plantbook.io/api/v1/plant/search",
        json={"results": [{"pid": "inventa tertia", "display_pid": "Inventa tertia"}]},
    )
    flow = await step(hass, await choose(hass, suggestion, "plantbook_access"), ACCESS)
    assert flow["step_id"] == "plant"
    plant = {"hub": "new_hub", "name": "Fern", "species": "Inventa", "image_upload": {}}
    assert (await step(hass, flow, plant))["step_id"] == "plantbook"
    flow = await step(hass, await step(hass, {"flow_id": flow["flow_id"]}, None), {})
    assert flow["errors"] == {"pid": "species_required"}
