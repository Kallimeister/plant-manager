from pathlib import Path

import custom_components
import pytest

# The test package brings its own custom_components folder, add the one of this repository
custom_components.__path__ = [str(Path(__file__).parent.parent / "custom_components")]


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Load custom_components from this repository."""


@pytest.fixture
def expected_lingering_timers():
    """The search for sensors waits a few seconds after every change."""
    return True
