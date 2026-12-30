"""The integration puts its blueprint into Home Assistant, but never overwrites a version changed by hand."""
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml_dict, parse_yaml

from custom_components.plant_manager.blueprint import (
    OWN_PATH, SHIPPED, _untouched, async_update_blueprint, checksum, languages, shipped_file,
)

IMPORTED = "Kallimeister/plant_notifications_de.yaml"


@pytest.fixture
async def folder(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)
    hass.config.language = "de"
    hass.config.components.add("automation")
    path = tmp_path / "blueprints/automation"
    path.mkdir(parents=True, exist_ok=True)
    return path


def put(folder: Path, name: str, text: str) -> Path:
    file = folder / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)
    return file


def older(language: str) -> str:
    """An unchanged file of another version: the text differs and the checksum fits."""
    text = shipped_file(language).read_text().replace("max: 10", "max: 9")
    data = parse_yaml(text)
    return text.replace(data["variables"]["blueprint_checksum"], checksum(data))


def test_checksums_of_all_languages():
    files = list(SHIPPED.glob("*.yaml"))
    assert len(files) >= 8
    assert all(_untouched(load_yaml_dict(file)) for file in files)


@pytest.mark.parametrize(
    ("language", "file"),
    [("de", "de"), ("de-CH", "de"), ("pt-BR", "pt-BR"), ("pt", "pt"), ("es-419", "es-419"), ("sv", "en")],
)
def test_language(language, file):
    assert shipped_file(language).stem == file


async def test_first_start(hass, folder):
    await async_update_blueprint(hass)
    data = load_yaml_dict(folder / OWN_PATH)
    assert data["blueprint"]["name"] == load_yaml_dict(shipped_file("de"))["blueprint"]["name"]
    assert _untouched(data)
    before = (folder / OWN_PATH).stat().st_mtime_ns
    await async_update_blueprint(hass)
    assert (folder / OWN_PATH).stat().st_mtime_ns == before


async def test_update_and_language(hass, folder):
    file = put(folder, OWN_PATH, older("de"))
    await async_update_blueprint(hass)
    assert load_yaml_dict(file)["max"] == 10
    hass.config.language = "fr"
    await async_update_blueprint(hass)
    assert load_yaml_dict(file)["blueprint"]["name"] == load_yaml_dict(shipped_file("fr"))["blueprint"]["name"]


async def add_hub(hass, name):
    result = await hass.config_entries.flow.async_init("plant_manager", context={"source": "import"}, data={"name": name})
    await hass.async_block_till_done()
    return result["result"]


def imported(text: str, language: str = "de") -> str:
    """Up to 2.0.0 the blueprint could be imported from GitHub, Home Assistant wrote the address into it."""
    address = f"https://github.com/Kallimeister/plant-manager/blob/beta/blueprints/automation/plant_manager/plant_notifications_{language}.yaml"
    return text.replace("  author: Kallimeister\n", f"  author: Kallimeister\n  source_url: {address}\n")


async def test_imported_is_updated_in_place(hass, folder):
    """An imported file keeps its path and language but loses its address. There is no second one."""
    hass.config.language = "en"
    file = put(folder, IMPORTED, imported(older("de")))
    # The automation that uses it works with the new version right away
    use = {"id": "1", "alias": "Plants", "use_blueprint": {"path": IMPORTED, "input": {"recipients": []}}}
    hass.config.components.remove("automation")
    assert await async_setup_component(hass, "automation", {"automation": [use]})
    with patch("homeassistant.config.load_yaml_config_file", return_value={"automation": [use]}):
        await async_update_blueprint(hass)
        await hass.async_block_till_done()
    automation = hass.data["automation"].get_entity("automation.plants")
    assert automation.action_script.max_runs == 10
    assert file.read_text() == shipped_file("de").read_text()
    # Without the address it is still recognized and keeps its language
    file.write_text(older("de"))
    await async_update_blueprint(hass)
    assert file.read_text() == shipped_file("de").read_text()
    assert not (folder / OWN_PATH).exists()


async def test_address_is_removed_from_current_version(hass, folder):
    file = put(folder, IMPORTED, imported(shipped_file("de").read_text()))
    assert "source_url" in load_yaml_dict(file)["blueprint"]
    await async_update_blueprint(hass)
    assert file.read_text() == shipped_file("de").read_text()


def test_no_blueprint_has_an_address():
    assert not [file for file in SHIPPED.glob("*.yaml") if "source_url" in load_yaml_dict(file)["blueprint"]]


def test_every_language_can_be_chosen_once():
    assert {"de", "en", "es", "pt"} <= set(languages())
    assert not {"es-419", "pt-BR"} & set(languages())
    for file in (SHIPPED.parent / "translations").glob("*.json"):
        options = json.loads(file.read_text())["selector"]["blueprint_language"]["options"]
        assert {"system", *(code.lower() for code in languages())} <= set(options)


async def test_choose_language(hass, folder):
    hub = await add_hub(hass, "Office")
    other = await add_hub(hass, "Kitchen")
    await async_update_blueprint(hass)
    old_import = put(folder, IMPORTED, shipped_file("de").read_text())
    copy = put(folder, "mine/copy.yaml", older("de").replace("mode: parallel", "mode: single"))
    before = copy.read_text()

    async def choose(language):
        flow = await hass.config_entries.options.async_init(hub.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "settings"})
        shown = {str(key): key.default() for key in flow["data_schema"].schema if key == "blueprint_language"}
        suggested = next(k.description for k in flow["data_schema"].schema if k == "blueprint_language")
        await hass.config_entries.options.async_configure(flow["flow_id"], {
            "custom_db_path": "/config/x.json", "image_base_dir": "/config/y", "blueprint_language": language,
        })
        await hass.async_block_till_done()
        return (suggested or {}).get("suggested_value", shown["blueprint_language"])

    assert await choose("fr") == "system"
    assert (folder / OWN_PATH).read_text() == old_import.read_text() == shipped_file("fr").read_text()
    assert other.options["blueprint_language"] == "fr"
    hass.config.language = "it"
    await async_update_blueprint(hass)  # the choice outlasts a restart
    assert (folder / OWN_PATH).read_text() == shipped_file("fr").read_text()
    assert await choose("system") == "fr"
    assert (folder / OWN_PATH).read_text() == shipped_file("it").read_text()
    assert copy.read_text() == before


@pytest.mark.parametrize("path", [OWN_PATH, IMPORTED])
async def test_changed_by_hand_stays(hass, folder, path):
    text = older("de").replace("mode: parallel", "mode: single")
    file = put(folder, path, text)
    await async_update_blueprint(hass)
    assert file.read_text() == text
    # Next to a changed import the current version is available, too
    assert (folder / OWN_PATH).exists()


async def test_other_blueprints_do_not_matter(hass, folder):
    broken = put(folder, "x/broken.yaml", "a: [")
    other = put(folder, "x/other.yaml", "blueprint: {name: x, domain: automation}\ntriggers: []\nactions: []\n")
    before = broken.read_text(), other.read_text()
    await async_update_blueprint(hass)
    assert (broken.read_text(), other.read_text()) == before
    assert (folder / OWN_PATH).exists()
