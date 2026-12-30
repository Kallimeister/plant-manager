"""The action "Check plants" starts the blueprint for the user who presses a button."""
import pytest
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_capture_events


async def check(hass, plants, user):
    await hass.services.async_call(
        "plant_manager", "check_plants", {"plants": plants}, blocking=True, context=Context(user_id=user)
    )


@pytest.fixture(autouse=True)
async def loaded(hass, species):
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "plant_manager", {})


async def test_check(hass):
    events = async_capture_events(hass, "plant_manager_check")
    for plants in ("all", "mine"):
        await check(hass, plants, "someone")
    assert [(e.data, e.context.user_id) for e in events] == [
        ({"scope": "all"}, "someone"), ({"scope": "mine"}, "someone")
    ]
    with pytest.raises(ServiceValidationError) as error:
        await check(hass, "all", None)
    assert error.value.translation_key == "check_needs_user"
    assert len(events) == 2


async def test_check_without_automation(hass):
    with pytest.raises(ServiceValidationError) as error:
        await check(hass, "all", "someone")
    assert error.value.translation_key == "check_no_automation"
