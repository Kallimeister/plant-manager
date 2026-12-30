import json
from pathlib import Path

import custom_components
import pytest

# The test package brings its own custom_components folder, add the one of this repository
custom_components.__path__ = [str(Path(__file__).parent.parent / "custom_components")]


@pytest.fixture(autouse=True)
def _custom_integrations(recorder_db_url, enable_custom_integrations):
    """Load custom_components from this repository. The database has to be prepared before."""


@pytest.fixture
def expected_lingering_timers():
    """The search for sensors waits a few seconds after every change."""
    return True


@pytest.fixture
def species(hass, tmp_path):
    """An own species in the default file, stored below the folder of this test."""
    hass.config.config_dir = str(tmp_path)
    folder = tmp_path / "plant_manager"
    folder.mkdir()
    (folder / "custom_profiles.json").write_text(
        json.dumps({"profiles": {"Epipremnum aureum": {"moisture": {"low1": 11}}}})
    )
    return folder
