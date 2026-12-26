"""Schnittstelle, die jede Datenquelle erfüllt."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from .models import DayStats


class ProviderError(Exception):
    """Fehler einer Datenquelle. ``reason`` ist zugleich der Übersetzungsschlüssel."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(detail or reason)
        self.reason = reason


class AuthError(ProviderError):
    """Zugangsdaten wurden abgelehnt."""


class AnalyticsProvider(ABC):
    """Lesende Datenquelle. Alle Methoden blockieren (Executor verwenden)."""

    @abstractmethod
    def check(self) -> None:
        """Verbindung, Rechte und Schema prüfen."""

    @abstractmethod
    def daily_stats(self, start: date, end: date) -> list[DayStats]:
        """Tageswerte im Zeitraum (inklusive), nur Tage mit Daten."""
