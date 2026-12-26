"""Datenbankzugriff. Je Abfrage eine kurze Verbindung."""

from __future__ import annotations

from datetime import date
from typing import Any

import pymysql

from ...core.models import DayStats
from ...core.provider import AnalyticsProvider, AuthError, ProviderError
from .queries import check_query, daily_query

_AUTH_CODES = {1045, 1698}
_REASONS = {
    1044: "no_permission",
    1142: "no_permission",
    1143: "no_permission",
    1049: "unknown_database",
    1054: "incompatible_schema",
    1146: "table_missing",
    2026: "tls_unavailable",
}


class WPStatisticsProvider(AnalyticsProvider):
    """Liest Tageswerte aus der Besuchertabelle von WP Statistics."""

    def __init__(
        self,
        host: str,
        port: int,
        database: str,
        username: str,
        password: str,
        prefix: str,
        use_tls: bool = False,
    ) -> None:
        self._prefix = prefix
        self._use_tls = use_tls
        self._connect_args: dict[str, Any] = {
            "host": host,
            "port": port,
            "database": database,
            "user": username,
            "password": password,
            "charset": "utf8mb4",
            "autocommit": True,
            "connect_timeout": 10,
            "read_timeout": 30,
            "write_timeout": 10,
        }
        if use_tls:
            # Verschlüsselt ohne Zertifikatsprüfung (im Heimnetz meist selbstsigniert).
            self._connect_args["ssl"] = {"check_hostname": False}
        else:
            # PyMySQL 1.2 würde sonst von sich aus verschlüsseln, wenn der Server es anbietet.
            self._connect_args["ssl_disabled"] = True

    def check(self) -> None:
        self._run(self._query(check_query))

    def daily_stats(self, start: date, end: date) -> list[DayStats]:
        rows = self._run(self._query(daily_query), (start, end))
        return [DayStats(day, int(visitors), int(views)) for day, visitors, views in rows]

    def _query(self, builder) -> str:
        try:
            return builder(self._prefix)
        except ValueError as err:
            raise ProviderError("invalid_prefix") from err

    def _run(self, query: str, params: tuple | None = None) -> tuple:
        # Fehlertexte enthalten Benutzer und Host und werden deshalb nicht weitergegeben.
        try:
            connection = pymysql.connect(**self._connect_args)
            try:
                with connection.cursor() as cursor:
                    if self._use_tls:
                        # PyMySQL fällt sonst stillschweigend auf Klartext zurück.
                        cursor.execute("SHOW SESSION STATUS LIKE 'Ssl_cipher'")
                        status = cursor.fetchone()
                        if not status or not status[1]:
                            raise ProviderError("tls_unavailable")
                    cursor.execute(query, params)
                    return cursor.fetchall()
            finally:
                connection.close()
        except ProviderError:
            raise
        except pymysql.MySQLError as err:
            code = err.args[0] if err.args and isinstance(err.args[0], int) else 0
            if code in _AUTH_CODES:
                raise AuthError("invalid_auth", f"database error {code}") from None
            raise ProviderError(
                _REASONS.get(code, "cannot_connect"), f"database error {code}"
            ) from None
        except OSError as err:
            raise ProviderError("cannot_connect", type(err).__name__) from None
