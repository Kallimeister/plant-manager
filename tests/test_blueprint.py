"""The integration puts its blueprint into Home Assistant, but never overwrites a version changed by hand."""
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml_dict, parse_yaml

from custom_components.plant_manager.blueprint import (
    OWN_PATH, SHIPPED, _untouched, async_update_blueprint, checksum, shipped_file,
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


async def test_imported_is_updated_in_place(hass, folder):
    """An imported file keeps its path, language and address. There is no second one."""
    hass.config.language = "en"
    source = load_yaml_dict(shipped_file("de"))["blueprint"]["source_url"]
    beta = source.replace("/main/", "/beta/")
    file = put(folder, IMPORTED, older("de").replace(source, beta))
    # The automation that uses it works with the new version right away
    use = {"id": "1", "alias": "Plants", "use_blueprint": {"path": IMPORTED, "input": {"recipients": []}}}
    hass.config.components.remove("automation")
    assert await async_setup_component(hass, "automation", {"automation": [use]})
    with patch("homeassistant.config.load_yaml_config_file", return_value={"automation": [use]}):
        await async_update_blueprint(hass)
        await hass.async_block_till_done()
    automation = hass.data["automation"].get_entity("automation.plants")
    assert automation.action_script.max_runs == 10
    data = load_yaml_dict(file)
    assert (data["max"], data["blueprint"]["source_url"]) == (10, beta)
    assert checksum(data) == checksum(load_yaml_dict(shipped_file("de")))
    assert not (folder / OWN_PATH).exists()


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
