"""Diagnosedaten ohne Zugangsdaten und ohne Titel."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from . import InsightsConfigEntry
from .const import CONF_DATABASE

TO_REDACT = {CONF_HOST, CONF_USERNAME, CONF_PASSWORD, CONF_DATABASE}
# Titel, Verweise und ähnliche Freitexte aus der Website bleiben außen vor.
_TEXT_KEYS = {"name", "title", "last_post_title"}


def _clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "**REDACTED**" if key in _TEXT_KEYS and item else _clean(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    if isinstance(value, date):
        return value.isoformat()
    return value


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: InsightsConfigEntry
) -> dict[str, Any]:
    return {
        "config": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "groups": {
            group: {
                "last_update_success": coordinator.last_update_success,
                "data": _clean(asdict(coordinator.data)) if coordinator.data else None,
            }
            for group, coordinator in entry.runtime_data.coordinators.items()
        },
    }
