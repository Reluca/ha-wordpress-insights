"""Gemeinsame Basis der Entitäten."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, GROUP_TRAFFIC
from .coordinator import InsightsCoordinator


class InsightsEntity(CoordinatorEntity[InsightsCoordinator]):
    """Entität einer Website."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: InsightsCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        # Die Besucher-Sensoren behalten ihre IDs aus 0.1.0, die übrigen tragen die Gruppe.
        group = "" if coordinator.group == GROUP_TRAFFIC else f"{coordinator.group}_"
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{group}{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"WordPress {entry.title}",
            manufacturer="WordPress Insights",
            model="WP Statistics",
            entry_type=DeviceEntryType.SERVICE,
        )
