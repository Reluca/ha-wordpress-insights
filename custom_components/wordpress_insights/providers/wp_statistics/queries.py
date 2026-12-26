"""SQL für das Schema von WP Statistics 14.x. Nur SELECT."""

from __future__ import annotations

import re

PREFIX_PATTERN = re.compile(r"[A-Za-z0-9_]{0,40}\Z")

# Benötigt nur die Spalten ID, last_counter und hits.
_CHECK = "SELECT `ID`, `last_counter`, `hits` FROM `{table}` LIMIT 0"
_DAILY = (
    "SELECT `last_counter`, COUNT(`ID`), COALESCE(SUM(`hits`), 0) FROM `{table}` "
    "WHERE `last_counter` BETWEEN %s AND %s GROUP BY `last_counter`"
)


def visitor_table(prefix: str) -> str:
    """Tabellenname; das Präfix wird geprüft, weil es nicht parametrisierbar ist."""
    if not PREFIX_PATTERN.match(prefix):
        raise ValueError("invalid table prefix")
    return f"{prefix}statistics_visitor"


def check_query(prefix: str) -> str:
    return _CHECK.format(table=visitor_table(prefix))


def daily_query(prefix: str) -> str:
    return _DAILY.format(table=visitor_table(prefix))
