"""Sensoren. Kennen nur das neutrale Datenmodell."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import tzinfo
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import InsightsConfigEntry
from .const import GROUP_CONTENT, GROUP_MAINTENANCE, GROUP_STATISTICS, GROUP_TRAFFIC
from .coordinator import InsightsCoordinator
from .core.models import PERIODS
from .entity import InsightsEntity

_MAX_STATE = 255


@dataclass(frozen=True, kw_only=True)
class InsightsSensorDescription(SensorEntityDescription):
    value: Callable[[Any, tzinfo], Any]
    attributes: Callable[[Any], dict[str, Any]] | None = None


def _history(field: str) -> Callable[[Any], dict[str, Any]]:
    def build(data) -> dict[str, Any]:
        return {
            "history": [
                {"date": item.day.isoformat(), "value": getattr(item, field)}
                for item in data.history
            ]
        }

    return build


def _comparison(period: str, field: str) -> Callable[[Any], dict[str, Any]]:
    def build(data) -> dict[str, Any]:
        current = getattr(data.periods[period], field)
        previous = getattr(data.periods[period], f"previous_{field}")
        if previous is None:
            return {}
        return {
            "previous": previous,
            "change_percent": (
                round((current - previous) * 100 / previous, 1) if previous else None
            ),
        }

    return build


def _traffic() -> tuple[InsightsSensorDescription, ...]:
    total = SensorStateClass.TOTAL_INCREASING
    return (
        InsightsSensorDescription(
            key="visitors_today",
            state_class=total,
            value=lambda data, _: data.today.visitors,
            attributes=_history("visitors"),
        ),
        InsightsSensorDescription(
            key="visitors_yesterday",
            value=lambda data, _: data.yesterday.visitors,
        ),
        InsightsSensorDescription(
            key="visitors_month",
            state_class=total,
            value=lambda data, _: data.month_visitors,
            attributes=lambda data: {"definition": "sum_of_daily_visitors"},
        ),
        InsightsSensorDescription(
            key="views_today",
            state_class=total,
            value=lambda data, _: data.today.views,
            attributes=_history("views"),
        ),
        InsightsSensorDescription(
            key="views_yesterday",
            value=lambda data, _: data.yesterday.views,
        ),
        InsightsSensorDescription(
            key="views_month",
            state_class=total,
            value=lambda data, _: data.month_views,
        ),
    )


def _period(period: str, field: str) -> InsightsSensorDescription:
    return InsightsSensorDescription(
        key=f"{field}_{period}",
        entity_registry_enabled_default=period in ("7d", "30d", "total"),
        value=lambda data, _: getattr(data.periods[period], field),
        attributes=_comparison(period, field),
    )


def _ranking(name: str, *, enabled: bool = True) -> InsightsSensorDescription:
    """Zustand = erster Platz, Liste als Attribut."""
    return InsightsSensorDescription(
        key=name,
        entity_registry_enabled_default=enabled,
        value=lambda data, _: (
            data.rankings[name][0].name[:_MAX_STATE] if data.rankings[name] else None
        ),
        attributes=lambda data: {"items": [asdict(item) for item in data.rankings[name]]},
    )


def _statistics() -> tuple[InsightsSensorDescription, ...]:
    return (
        *(
            _period(period, field)
            for field in ("visitors", "views")
            for period in (*PERIODS, "total")
        ),
        _ranking("top_today"),
        _ranking("top_7d"),
        _ranking("top_30d"),
        _ranking("channels"),
        _ranking("referrers"),
        _ranking("countries", enabled=False),
        _ranking("devices", enabled=False),
        _ranking("browsers", enabled=False),
        _ranking("platforms", enabled=False),
        InsightsSensorDescription(
            key="excluded_30d",
            entity_registry_enabled_default=False,
            value=lambda data, _: data.excluded_30d,
            attributes=lambda data: {
                "items": [asdict(item) for item in data.rankings["exclusions"]]
            },
        ),
    )


def _count(key: str, *, enabled: bool = True) -> InsightsSensorDescription:
    return InsightsSensorDescription(
        key=key,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=enabled,
        value=lambda data, _: data.counts[key],
    )


def _content() -> tuple[InsightsSensorDescription, ...]:
    return (
        _count("comments_pending"),
        _count("comments_approved"),
        _count("comments_today"),
        _count("comments_spam", enabled=False),
        _count("comments_trash", enabled=False),
        _count("posts_published"),
        _count("posts_draft"),
        _count("posts_scheduled"),
        _count("posts_pending"),
        _count("posts_month"),
        _count("posts_year"),
        _count("pages_published"),
        _count("media", enabled=False),
        _count("categories", enabled=False),
        _count("tags", enabled=False),
        _count("users", enabled=False),
        InsightsSensorDescription(
            key="next_scheduled",
            device_class=SensorDeviceClass.TIMESTAMP,
            value=lambda data, zone: (
                data.scheduled[0].start.replace(tzinfo=zone) if data.scheduled else None
            ),
            attributes=lambda data: {
                "title": data.scheduled[0].title if data.scheduled else None
            },
        ),
        InsightsSensorDescription(
            key="last_post",
            value=lambda data, _: (
                data.last_post_title[:_MAX_STATE] if data.last_post_title else None
            ),
            attributes=lambda data: {
                "published": (
                    data.last_post_date.date().isoformat() if data.last_post_date else None
                )
            },
        ),
        InsightsSensorDescription(
            key="days_since_last_post",
            device_class=SensorDeviceClass.DURATION,
            native_unit_of_measurement="d",
            value=lambda data, _: data.days_since_last_post,
        ),
    )


def _simple(key: str, field: str) -> InsightsSensorDescription:
    return InsightsSensorDescription(
        key=key, value=lambda data, _: getattr(data, field)
    )


def _maintenance() -> tuple[InsightsSensorDescription, ...]:
    return (
        _simple("wordpress_version", "version"),
        InsightsSensorDescription(
            key="core_updates",
            value=lambda data, _: data.core_updates,
            attributes=lambda data: {"new_version": data.core_update},
        ),
        _simple("plugin_updates", "plugin_updates"),
        _simple("theme_updates", "theme_updates"),
        _simple("active_plugins", "active_plugins"),
        _simple("active_theme", "theme"),
    )


SENSORS = {
    GROUP_TRAFFIC: _traffic,
    GROUP_STATISTICS: _statistics,
    GROUP_CONTENT: _content,
    GROUP_MAINTENANCE: _maintenance,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InsightsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        InsightsSensor(coordinator, description)
        for group, coordinator in entry.runtime_data.coordinators.items()
        for description in SENSORS[group]()
    )


class InsightsSensor(InsightsEntity, SensorEntity):
    """Eine Kennzahl einer Website."""

    entity_description: InsightsSensorDescription
    _unrecorded_attributes = frozenset({"history", "items"})

    def __init__(
        self,
        coordinator: InsightsCoordinator,
        description: InsightsSensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value(
            self.coordinator.data, self.coordinator.time_zone
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attributes is None or self.coordinator.data is None:
            return None
        return self.entity_description.attributes(self.coordinator.data)
