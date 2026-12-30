"""A new picture is shown before saving, and pictures that are not used do not stay behind."""
from contextlib import contextmanager
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from PIL import Image
from test_first_start import DOMAIN, SPECIES, add_hub

FILE_ID = "0123456789abcdef0123456789abcdef"


@pytest.fixture
async def hub(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)  # pictures go to a folder of this test
    assert await async_setup_component(hass, "http", {})
    return await add_hub(hass, "Office")


@pytest.fixture(autouse=True)
def upload(tmp_path):
    @contextmanager
    def file(hass, file_id):
        picture = Image.new("RGB", (1500, 900), "green")
        picture.paste("blue", (750, 0, 1500, 900))
        picture.save(tmp_path / "photo.jpg")
        yield tmp_path / "photo.jpg"

    with patch("custom_components.plant_manager.pictures.process_uploaded_file", file):
        yield


def stored(hass):
    return len(hass.data["image_upload"].data)


async def fill_in(hass, hub, **values):
    flows = hass.config_entries.subentries
    flow = await flows.async_init((hub.entry_id, "plant"), context={"source": SOURCE_USER})
    flow = await flows.async_configure(flow["flow_id"], {})
    return await flows.async_configure(
        flow["flow_id"], {"hub": hub.entry_id, "name": "Fern", "species": SPECIES, **values}
    )


def crop_url(result):
    assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "picture")
    return next(field for key, field in result["data_schema"].schema.items() if key == "crop").config["url"]


def saved(hass, hub):
    """Path and size of the picture of the only plant."""
    path = next(iter(hub.subentries.values())).data["image_path"]
    folder = hass.data["image_upload"].image_dir
    with Image.open(folder / path.split("/")[4] / "original") as picture:
        return path, picture.size, picture.convert("RGB").getpixel((5, 5))


async def test_save_without_cropping(hass, hub):
    flows = hass.config_entries.subentries
    result = await fill_in(hass, hub, image_upload=FILE_ID)
    assert crop_url(result).startswith("/api/image/serve/")
    result = await flows.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    path, size, _ = saved(hass, hub)
    assert size == (1024, 614)
    assert stored(hass) == 1

    # Editing without a new picture does not ask again
    plant = next(iter(hub.subentries.values()))
    flow = await flows.async_init(
        (hub.entry_id, "plant"), context={"source": SOURCE_RECONFIGURE, "subentry_id": plant.subentry_id}
    )
    result = await flows.async_configure(
        flow["flow_id"], {"hub": hub.entry_id, "name": "Fern", "species": SPECIES, "image_path": "Upload: Fern"}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert saved(hass, hub)[0] == path


async def test_crop(hass, hub):
    result = await fill_in(hass, hub, image_upload=FILE_ID)
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"crop": {"x": 0.5, "y": 0.25, "size": 0.5}}
    )
    await hass.async_block_till_done()
    _, size, color = saved(hass, hub)
    assert size == (307, 307)
    assert color[2] > 200 > color[1]  # right half is blue
    assert stored(hass) == 1


async def test_another_picture(hass, hub):
    result = await fill_in(hass, hub, image_upload=FILE_ID)
    url = crop_url(result)
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"image_upload": FILE_ID})
    assert crop_url(result) != url
    assert stored(hass) == 1


async def test_cancel_removes_picture(hass, hub):
    result = await fill_in(hass, hub, image_upload=FILE_ID)
    assert stored(hass) == 1
    hass.config_entries.subentries.async_abort(result["flow_id"])
    await hass.async_block_till_done()
    assert stored(hass) == 0


@pytest.mark.parametrize("start", ["/config/www/", "/local/"])
async def test_crop_existing_picture(hass, hub, tmp_path, start):
    file = tmp_path / "www" / "my fern (1).png"
    file.parent.mkdir()
    Image.new("RGB", (400, 200), "green").save(file)
    before = file.read_bytes()
    result = await fill_in(hass, hub, image_path=start + file.name)
    assert crop_url(result) == "/local/my%20fern%20%281%29.png"
    await hass.config_entries.subentries.async_configure(result["flow_id"], {"crop": {"x": 0, "y": 0, "size": 1}})
    await hass.async_block_till_done()
    assert saved(hass, hub)[1] == (200, 200)
    assert file.read_bytes() == before


@pytest.mark.parametrize("path", ["https://example.com/fern.png", "/local/../secrets.yaml", "/local/missing.png"])
async def test_no_crop_for_other_paths(hass, hub, tmp_path, path):
    (tmp_path / "secrets.yaml").write_text("x")
    result = await fill_in(hass, hub, image_path=path)
    assert result["type"] is FlowResultType.CREATE_ENTRY
