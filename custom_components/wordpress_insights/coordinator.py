"""Ein Koordinator je Gruppe, jeweils mit eigenem Intervall."""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, tzinfo
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_SSL,
    CONF_USERNAME,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DATABASE,
    CONF_PREFIX,
    CONF_TIME_ZONE,
    DOMAIN,
    GROUP_CONTENT,
    GROUP_MAINTENANCE,
    GROUP_STATISTICS,
    GROUP_TRAFFIC,
    UPDATE_INTERVALS,
)
from .core.models import query_start, summarize
from .core.provider import AuthError, ProviderError
from .providers.mariadb import Database
from .providers.wordpress import WordPressProvider
from .providers.wp_statistics import WPStatisticsProvider

_LOGGER = logging.getLogger(__name__)

# Fehler, die der Nutzer selbst beheben muss (Rechte, Sichten, Schema).
_SETUP_ERRORS = ("no_permission", "table_missing", "incompatible_schema")


def create_database(data: Mapping[str, Any]) -> Database:
    return Database(
        host=data[CONF_HOST],
        port=data[CONF_PORT],
        database=data[CONF_DATABASE],
        username=data[CONF_USERNAME],
        password=data[CONF_PASSWORD],
        prefix=data[CONF_PREFIX],
        use_tls=data[CONF_SSL],
    )


class InsightsCoordinator(DataUpdateCoordinator[Any]):
    """Holt die Kennzahlen einer Gruppe."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        group: str,
        time_zone: tzinfo,
        fetch: Callable[[datetime], Any],
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title} {group}",
            update_interval=UPDATE_INTERVALS[group],
        )
        self.group = group
        self.time_zone = time_zone
        self._fetch = fetch

    @property
    def issue_id(self) -> str:
        return f"{self.config_entry.entry_id}_{self.group}"

    async def _async_update_data(self) -> Any:
        now = dt_util.now(self.time_zone).replace(tzinfo=None)
        try:
            data = await self.hass.async_add_executor_job(self._fetch, now)
        except AuthError as err:
            raise ConfigEntryAuthFailed from err
        except ProviderError as err:
            if self.group != GROUP_TRAFFIC and err.reason in _SETUP_ERRORS:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    self.issue_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key=f"group_{self.group}",
                    translation_placeholders={"site": self.config_entry.title},
                )
            raise UpdateFailed(f"{err.reason}: {err}") from err
        ir.async_delete_issue(self.hass, DOMAIN, self.issue_id)
        return data


@dataclass
class InsightsRuntime:
    """Koordinatoren der aktiven Gruppen."""

    coordinators: dict[str, InsightsCoordinator]


def create_coordinators(
    hass: HomeAssistant, entry: ConfigEntry, time_zone: tzinfo
) -> InsightsRuntime:
    database = create_database(entry.data)
    statistics = WPStatisticsProvider(database)
    wordpress = WordPressProvider(database)

    def traffic(now: datetime):
        today = now.date()
        return summarize(statistics.daily_stats(query_start(today), today), today)

    fetchers = {
        GROUP_TRAFFIC: traffic,
        GROUP_STATISTICS: lambda now: statistics.statistics(now.date()),
        GROUP_CONTENT: wordpress.content,
        GROUP_MAINTENANCE: lambda now: wordpress.maintenance(),
    }
    return InsightsRuntime(
        {
            group: InsightsCoordinator(hass, entry, group, time_zone, fetch)
            for group, fetch in fetchers.items()
            if group == GROUP_TRAFFIC or entry.options.get(group, False)
        }
    )
