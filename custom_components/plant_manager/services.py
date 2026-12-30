"""Aktion „Pflanzen prüfen“, damit Buttons auf dem Dashboard ohne eigenes Skript auskommen."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError

from .const import DOMAIN

SERVICE_CHECK = "check_plants"
# Auf dieses Ereignis hört der Blueprint. Eigene Skripte lösen es direkt aus, der Name bleibt daher
EVENT_CHECK = f"{DOMAIN}_check"


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    @callback
    def _check(call: ServiceCall) -> None:
        # Beides bliebe sonst ohne jede Meldung: Der Blueprint findet den Empfänger über den Benutzer
        if not call.context.user_id:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="check_needs_user")
        if not hass.bus.async_listeners().get(EVENT_CHECK):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="check_no_automation")
        hass.bus.async_fire(EVENT_CHECK, {"scope": call.data["plants"]}, context=call.context)

    hass.services.async_register(
        DOMAIN, SERVICE_CHECK, _check,
        schema=vol.Schema({vol.Required("plants"): vol.In(["all", "mine"])}),
    )
