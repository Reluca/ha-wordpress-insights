"""Diagnosedaten ohne Zugangsdaten."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from . import InsightsConfigEntry
from .const import CONF_DATABASE

TO_REDACT = {CONF_HOST, CONF_USERNAME, CONF_PASSWORD, CONF_DATABASE}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: InsightsConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = asdict(coordinator.data)
    data["today"]["day"] = data["today"]["day"].isoformat()
    data["yesterday"]["day"] = data["yesterday"]["day"].isoformat()
    data["history"] = [
        {**item, "day": item["day"].isoformat()} for item in data["history"]
    ]
    return {
        "config": async_redact_data(dict(entry.data), TO_REDACT),
        "last_update_success": coordinator.last_update_success,
        "data": data,
    }
