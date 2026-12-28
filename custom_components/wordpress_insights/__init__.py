"""WordPress Insights: WordPress-Kennzahlen als Home-Assistant-Entitäten."""

from __future__ import annotations

import asyncio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from .const import CONF_TIME_ZONE, DOMAIN, GROUP_TRAFFIC, OPTIONAL_GROUPS
from .coordinator import InsightsRuntime, create_coordinators

PLATFORMS = [Platform.CALENDAR, Platform.EVENT, Platform.SENSOR]

type InsightsConfigEntry = ConfigEntry[InsightsRuntime]


async def async_setup_entry(hass: HomeAssistant, entry: InsightsConfigEntry) -> bool:
    time_zone = await dt_util.async_get_time_zone(entry.data[CONF_TIME_ZONE])
    runtime = create_coordinators(hass, entry, time_zone)
    # Nur die Besucherzahlen dürfen die Einrichtung aufhalten.
    await runtime.coordinators[GROUP_TRAFFIC].async_config_entry_first_refresh()
    await asyncio.gather(
        *(
            coordinator.async_refresh()
            for group, coordinator in runtime.coordinators.items()
            if group != GROUP_TRAFFIC
        )
    )
    _remove_disabled_groups(hass, entry, runtime)
    entry.runtime_data = runtime
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


def _remove_disabled_groups(
    hass: HomeAssistant, entry: InsightsConfigEntry, runtime: InsightsRuntime
) -> None:
    """Entitäten und Hinweise abgewählter Gruppen entfernen."""
    registry = er.async_get(hass)
    for group in OPTIONAL_GROUPS:
        if group in runtime.coordinators:
            continue
        ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_{group}")
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if entity.unique_id.startswith(f"{entry.entry_id}_{group}_"):
                registry.async_remove(entity.entity_id)


async def async_unload_entry(hass: HomeAssistant, entry: InsightsConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
