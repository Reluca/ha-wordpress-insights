"""Sensoren. Kennen nur das neutrale Datenmodell."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import InsightsConfigEntry
from .const import DOMAIN
from .coordinator import InsightsCoordinator
from .core.models import AnalyticsData


@dataclass(frozen=True, kw_only=True)
class InsightsSensorDescription(SensorEntityDescription):
    value: Callable[[AnalyticsData], int]
    attributes: Callable[[AnalyticsData], dict[str, Any]] | None = None


def _history(field: str) -> Callable[[AnalyticsData], dict[str, Any]]:
    def build(data: AnalyticsData) -> dict[str, Any]:
        return {
            "history": [
                {"date": item.day.isoformat(), "value": getattr(item, field)}
                for item in data.history
            ]
        }

    return build


def _month_visitors_note(data: AnalyticsData) -> dict[str, Any]:
    return {"definition": "sum_of_daily_visitors"}


SENSORS: tuple[InsightsSensorDescription, ...] = (
    InsightsSensorDescription(
        key="visitors_today",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value=lambda data: data.today.visitors,
        attributes=_history("visitors"),
    ),
    InsightsSensorDescription(
        key="visitors_yesterday",
        value=lambda data: data.yesterday.visitors,
    ),
    InsightsSensorDescription(
        key="visitors_month",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value=lambda data: data.month_visitors,
        attributes=_month_visitors_note,
    ),
    InsightsSensorDescription(
        key="views_today",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value=lambda data: data.today.views,
        attributes=_history("views"),
    ),
    InsightsSensorDescription(
        key="views_yesterday",
        value=lambda data: data.yesterday.views,
    ),
    InsightsSensorDescription(
        key="views_month",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value=lambda data: data.month_views,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InsightsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        InsightsSensor(entry.runtime_data, description) for description in SENSORS
    )


class InsightsSensor(CoordinatorEntity[InsightsCoordinator], SensorEntity):
    """Eine Kennzahl einer Website."""

    entity_description: InsightsSensorDescription
    _attr_has_entity_name = True
    _unrecorded_attributes = frozenset({"history"})

    def __init__(
        self,
        coordinator: InsightsCoordinator,
        description: InsightsSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self.entity_description = description
        self._attr_translation_key = description.key
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"WordPress {entry.title}",
            manufacturer="WordPress Insights",
            model="WP Statistics",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> int:
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attributes is None:
            return None
        return self.entity_description.attributes(self.coordinator.data)
