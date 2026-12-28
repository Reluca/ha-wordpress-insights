"""Datenquellen-neutrale Modelle und Zeiträume (ohne Home-Assistant-Abhängigkeit)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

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


PERIODS = {"7d": 7, "30d": 30, "90d": 90, "365d": 365}


@dataclass(frozen=True)
class Period:
    """Summe eines Zeitraums, optional mit dem gleich langen Zeitraum davor."""

    visitors: int
    views: int
    previous_visitors: int | None = None
    previous_views: int | None = None


@dataclass(frozen=True)
class Ranked:
    """Eintrag einer Rangliste."""

    name: str
    value: int


@dataclass(frozen=True)
class StatisticsData:
    """Erweiterte Statistik. Schlüssel sind zugleich Sensorbestandteile."""

    periods: dict[str, Period]
    rankings: dict[str, tuple[Ranked, ...]]
    excluded_30d: int


@dataclass(frozen=True)
class ScheduledPost:
    start: datetime  # Ortszeit der Website, ohne Zeitzone
    title: str


@dataclass(frozen=True)
class ContentData:
    """Zahlen und wenige Titel. Keine Angaben zu Personen."""

    counts: dict[str, int]
    scheduled: tuple[ScheduledPost, ...]
    last_post_title: str | None
    last_post_date: datetime | None
    days_since_last_post: int | None
    newest_pending_comment: int


@dataclass(frozen=True)
class MaintenanceData:
    """Stand der Installation; ``None`` = nicht in der Datenbank zu finden."""

    version: str | None
    core_update: str | None
    core_updates: int | None
    plugin_updates: int | None
    theme_updates: int | None
    active_plugins: int | None
    theme: str | None


@dataclass(frozen=True)
class SiteInfo:
    title: str | None
    time_zone: str | None


def build_periods(
    visitor_days: list[DayStats],
    summary_days: list[DayStats],
    purged: tuple[int, int],
    today: date,
) -> dict[str, Period]:
    """Zeiträume wie in WP Statistics (inklusive heute) samt Vorzeitraum.

    Je Tag gelten die Besucherzeilen; ist der Tag dort gelöscht, die Tagessumme.
    ``purged`` sind die beim Löschen in ``historical`` verschobenen Werte und
    zählen nur für „Gesamt“, zusammen mit den noch vorhandenen Zeilen.
    """
    merged = {item.day: item for item in summary_days}
    merged.update({item.day: item for item in visitor_days})

    def total(first: date, last: date) -> tuple[int, int]:
        items = [item for day, item in merged.items() if first <= day <= last]
        return sum(i.visitors for i in items), sum(i.views for i in items)

    periods = {}
    for key, length in PERIODS.items():
        first = today - timedelta(days=length - 1)
        current = total(first, today)
        previous = total(first - timedelta(days=length), first - timedelta(days=1))
        periods[key] = Period(*current, *previous)
    periods["total"] = Period(
        sum(i.visitors for i in visitor_days) + purged[0],
        sum(i.views for i in visitor_days) + purged[1],
    )
    return periods
