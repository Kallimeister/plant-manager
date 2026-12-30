"""Pictures are cropped as chosen, and pictures that are not used do not stay behind."""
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


async def fill_in(hass, entry, **values):
    flows = hass.config_entries.subentries
    flow = await flows.async_init((entry.entry_id, "plant"), context={"source": SOURCE_USER})
    flow = await flows.async_configure(flow["flow_id"], {})
    return await flows.async_configure(
        flow["flow_id"], {"hub": entry.entry_id, "name": "Fern", "species": SPECIES, "image_upload": {}, **values}
    )


def field_url(result):
    """Current picture shown by the field."""
    return next(f for key, f in result["data_schema"].schema.items() if key == "image_upload").config.get("url")


def saved(hass, hub):
    """Path and size of the picture of the only plant."""
    path = next(iter(hub.subentries.values())).data["image_path"]
    folder = hass.data["image_upload"].image_dir
    with Image.open(folder / path.split("/")[4] / "original") as picture:
        return path, picture.size, picture.convert("RGB").getpixel((5, 5))


async def edit(hass, hub, **values):
    """Open the only plant and save it, return the form and the result."""
    flows = hass.config_entries.subentries
    plant = next(iter(hub.subentries.values()))
    form = await flows.async_init(
        (hub.entry_id, "plant"), context={"source": SOURCE_RECONFIGURE, "subentry_id": plant.subentry_id}
    )
    shown = {str(key): (key.description or {}).get("suggested_value") for key in form["data_schema"].schema}
    result = await flows.async_configure(form["flow_id"], {
        "hub": hub.entry_id, "name": "Fern", "species": SPECIES, "image_upload": {},
        **({"image_path": shown["image_path"]} if shown["image_path"] else {}), **values,
    })
    await hass.async_block_till_done()
    return form, result


async def test_upload_without_cropping(hass, hub):
    result = await fill_in(hass, hub, image_upload={"file_id": FILE_ID})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    path, size, _ = saved(hass, hub)
    assert size == (1024, 614)

    # Editing shows the picture and keeps it
    form, result = await edit(hass, hub)
    assert field_url(form) == path.replace("512x512", "original")
    assert result["reason"] == "reconfigure_successful"
    assert saved(hass, hub)[0] == path
    assert stored(hass) == 1


async def test_crop_new_and_current_picture(hass, hub):
    await fill_in(hass, hub, image_upload={"file_id": FILE_ID, "x": 0.5, "y": 0.25, "size": 0.5})
    await hass.async_block_till_done()
    _, size, color = saved(hass, hub)
    assert size == (450, 450)
    assert color[2] > 200 > color[1]  # right half is blue

    await edit(hass, hub, image_upload={"x": 0, "y": 0, "size": 0.5})
    assert saved(hass, hub)[1] == (225, 225)
    assert stored(hass) == 1


async def test_chosen_picture_wins_over_crop_of_the_old_one(hass, hub):
    await fill_in(hass, hub, image_upload={"file_id": FILE_ID})
    await hass.async_block_till_done()
    await edit(hass, hub, image_upload={"x": 0, "y": 0, "size": 0.5}, image_path="/local/other.png")
    assert next(iter(hub.subentries.values())).data["image_path"] == "/local/other.png"
    assert stored(hass) == 0


async def test_field_not_loaded(hass, hub):
    """Without a value of the own field, the standard field follows."""
    flows = hass.config_entries.subentries
    flow = await flows.async_init((hub.entry_id, "plant"), context={"source": SOURCE_USER})
    await flows.async_configure(flow["flow_id"], {})
    result = await flows.async_configure(
        flow["flow_id"], {"hub": hub.entry_id, "name": "Fern", "species": SPECIES}
    )
    assert result["step_id"] == "picture"
    result = await flows.async_configure(result["flow_id"], {"image_upload": FILE_ID})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert saved(hass, hub)[1] == (1024, 614)


async def test_cancel_removes_picture(hass, hub):
    # A new hub needs one more step, the dialog is cancelled there
    result = await fill_in(hass, hub, hub="new_hub", image_upload={"file_id": FILE_ID})
    assert result["step_id"] == "hub"
    assert stored(hass) == 1
    hass.config_entries.subentries.async_abort(result["flow_id"])
    await hass.async_block_till_done()
    assert stored(hass) == 0


@pytest.mark.parametrize("start", ["/config/www/", "/local/"])
async def test_crop_own_file(hass, hub, tmp_path, start):
    file = tmp_path / "www" / "my fern (1).png"
    file.parent.mkdir()
    Image.new("RGB", (400, 200), "green").save(file)
    before = file.read_bytes()
    await fill_in(hass, hub, image_path=start + file.name)
    await hass.async_block_till_done()
    form, _ = await edit(hass, hub, image_upload={"x": 0, "y": 0, "size": 1})
    assert field_url(form) == "/local/my%20fern%20%281%29.png"
    assert saved(hass, hub)[1] == (200, 200)
    assert file.read_bytes() == before


@pytest.mark.parametrize("path", ["https://example.com/fern.png", "/local/../secrets.yaml", "/local/missing.png"])
async def test_no_preview_for_other_paths(hass, hub, tmp_path, path):
    (tmp_path / "secrets.yaml").write_text("x")
    await fill_in(hass, hub, image_path=path)
    await hass.async_block_till_done()
    form, _ = await edit(hass, hub)
    assert field_url(form) is None
