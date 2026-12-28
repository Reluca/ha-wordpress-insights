"""Datenquelle WP Statistics."""

from __future__ import annotations

from datetime import date, timedelta

from ...core.models import (
    PERIODS,
    DayStats,
    Ranked,
    StatisticsData,
    build_periods,
)
from ...core.provider import AnalyticsProvider
from ..mariadb import Database
from . import queries


def _days(rows: tuple) -> list[DayStats]:
    return [DayStats(day, int(visitors), int(views)) for day, visitors, views in rows]


def _ranked(rows: tuple) -> tuple[Ranked, ...]:
    return tuple(Ranked(str(name), int(value)) for name, value in rows if name)


class WPStatisticsProvider(AnalyticsProvider):
    """Liest Besucherzahlen und Ranglisten."""

    def __init__(self, database: Database) -> None:
        self._db = database

    def check(self) -> None:
        self._db.run({"check": (queries.CHECK, None)})

    def daily_stats(self, start: date, end: date) -> list[DayStats]:
        return _days(self._db.run({"daily": (queries.DAILY, (start, end))})["daily"])

    def statistics(self, today: date) -> StatisticsData:
        def span(length: int) -> tuple[date, date]:
            return today - timedelta(days=length - 1), today

        oldest = today - timedelta(days=2 * max(PERIODS.values()))
        month = span(30)
        wanted: dict = {
            "days": (queries.ALL_DAYS, None),
            "summary": (queries.SUMMARY_DAYS, (oldest,)),
            "purged": (queries.PURGED, None),
            "top_today": (queries.TOP_CONTENT, span(1)),
            "top_7d": (queries.TOP_CONTENT, span(7)),
            "top_30d": (queries.TOP_CONTENT, month),
            "excluded": (queries.EXCLUSIONS, month),
        }
        wanted.update({name: (sql, month) for name, sql in queries.BREAKDOWNS.items()})
        rows = self._db.run(wanted)
        purged = {category: int(value) for category, value in rows["purged"]}
        rankings = {
            name: _ranked(rows[name])
            for name in ("top_today", "top_7d", "top_30d", *queries.BREAKDOWNS)
        }
        rankings["exclusions"] = _ranked(rows["excluded"])
        return StatisticsData(
            periods=build_periods(
                _days(rows["days"]),
                _days(rows["summary"]),
                (purged.get("visitors", 0), purged.get("visits", 0)),
                today,
            ),
            rankings=rankings,
            excluded_30d=sum(item.value for item in rankings["exclusions"]),
        )
