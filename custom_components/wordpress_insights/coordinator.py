"""Zentrale Aktualisierung."""

from __future__ import annotations

import logging
from collections.abc import Mapping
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
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import CONF_DATABASE, CONF_PREFIX, CONF_TIME_ZONE, DOMAIN, UPDATE_INTERVAL
from .core.models import AnalyticsData, query_start, summarize
from .core.provider import AnalyticsProvider, AuthError, ProviderError
from .providers.wp_statistics import WPStatisticsProvider

_LOGGER = logging.getLogger(__name__)


def create_provider(data: Mapping[str, Any]) -> AnalyticsProvider:
    return WPStatisticsProvider(
        host=data[CONF_HOST],
        port=data[CONF_PORT],
        database=data[CONF_DATABASE],
        username=data[CONF_USERNAME],
        password=data[CONF_PASSWORD],
        prefix=data[CONF_PREFIX],
        use_tls=data[CONF_SSL],
    )


class InsightsCoordinator(DataUpdateCoordinator[AnalyticsData]):
    """Holt die Kennzahlen einer Website."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
        )
        self.provider = create_provider(entry.data)

    async def _async_update_data(self) -> AnalyticsData:
        time_zone = await dt_util.async_get_time_zone(
            self.config_entry.data[CONF_TIME_ZONE]
        )
        today = dt_util.now(time_zone).date()
        try:
            days = await self.hass.async_add_executor_job(
                self.provider.daily_stats, query_start(today), today
            )
        except AuthError as err:
            raise ConfigEntryAuthFailed from err
        except ProviderError as err:
            raise UpdateFailed(f"{err.reason}: {err}") from err
        return summarize(days, today)
