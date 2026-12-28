"""Ereignis für neue Kommentare, die auf Freigabe warten."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import InsightsConfigEntry
from .const import GROUP_CONTENT
from .coordinator import InsightsCoordinator
from .entity import InsightsEntity

EVENT_PENDING = "pending_comment"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InsightsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    if coordinator := entry.runtime_data.coordinators.get(GROUP_CONTENT):
        async_add_entities([NewCommentEvent(coordinator)])


class NewCommentEvent(InsightsEntity, EventEntity):
    """Löst aus, wenn ein neuer Kommentar wartet. Ohne Text und Verfasser."""

    _attr_event_types = [EVENT_PENDING]

    def __init__(self, coordinator: InsightsCoordinator) -> None:
        super().__init__(coordinator, "new_comment")
        self._newest: int | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Stand des letzten Ereignisses, damit ein Neustart nichts doppelt meldet.
        last = await self.async_get_last_event_data()
        attributes = last.last_event_attributes if last else None
        if attributes and "comment_id" in attributes:
            self._newest = attributes["comment_id"]
        elif self.coordinator.data is not None:
            self._newest = self.coordinator.data.newest_pending_comment
        self._handle_coordinator_update()

    @callback
    def _handle_coordinator_update(self) -> None:
        data = self.coordinator.data
        if data is not None and self.coordinator.last_update_success:
            newest = data.newest_pending_comment
            if self._newest is None:
                self._newest = newest
            elif newest > self._newest:
                self._newest = newest
                self._trigger_event(
                    EVENT_PENDING,
                    {"comment_id": newest, "pending": data.counts["comments_pending"]},
                )
        self.async_write_ha_state()
