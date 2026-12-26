"""Datenquellen-neutrale Modelle und Zeiträume (ohne Home-Assistant-Abhängigkeit)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

HISTORY_DAYS = 7


@dataclass(frozen=True)
class DayStats:
    """Werte eines Tages."""

    day: date
    visitors: int
    views: int


@dataclass(frozen=True)
class AnalyticsData:
    """Aufbereitete Kennzahlen zum Stichtag."""

    today: DayStats
    yesterday: DayStats
    month_visitors: int
    month_views: int
    history: tuple[DayStats, ...]


def query_start(today: date) -> date:
    """Erster Tag, der für Monat und Verlauf benötigt wird."""
    return min(today.replace(day=1), today - timedelta(days=HISTORY_DAYS - 1))


def summarize(days: list[DayStats], today: date) -> AnalyticsData:
    """Tageswerte zusammenfassen. Tage ohne Eintrag zählen als 0."""
    by_day = {item.day: item for item in days}

    def get(day: date) -> DayStats:
        return by_day.get(day, DayStats(day, 0, 0))

    month = [item for item in days if today.replace(day=1) <= item.day <= today]
    return AnalyticsData(
        today=get(today),
        yesterday=get(today - timedelta(days=1)),
        month_visitors=sum(item.visitors for item in month),
        month_views=sum(item.views for item in month),
        history=tuple(
            get(today - timedelta(days=offset))
            for offset in range(HISTORY_DAYS - 1, -1, -1)
        ),
    )
