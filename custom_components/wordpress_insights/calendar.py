"""Kalender der geplanten Beiträge und Seiten."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import InsightsConfigEntry
from .const import GROUP_CONTENT
from .coordinator import InsightsCoordinator
from .entity import InsightsEntity

_DURATION = timedelta(minutes=15)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InsightsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    if coordinator := entry.runtime_data.coordinators.get(GROUP_CONTENT):
        async_add_entities([ScheduledPostsCalendar(coordinator)])


class ScheduledPostsCalendar(InsightsEntity, CalendarEntity):
    """Je geplantem Beitrag ein Termin zum Veröffentlichungszeitpunkt."""

    def __init__(self, coordinator: InsightsCoordinator) -> None:
        super().__init__(coordinator, "scheduled_posts")

    def _events(self) -> list[CalendarEvent]:
        if self.coordinator.data is None:
            return []
        events = []
        for post in self.coordinator.data.scheduled:
            start = post.start.replace(tzinfo=self.coordinator.time_zone)
            events.append(
                CalendarEvent(start=start, end=start + _DURATION, summary=post.title or "—")
            )
        return events

    @property
    def event(self) -> CalendarEvent | None:
        now = dt_util.now()
        return next((item for item in self._events() if item.end > now), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        return [
            item for item in self._events() if item.end > start_date and item.start < end_date
        ]
