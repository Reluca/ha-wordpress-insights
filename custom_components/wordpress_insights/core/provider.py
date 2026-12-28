"""Schnittstellen der Datenquellen."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime

from .models import ContentData, DayStats, MaintenanceData, SiteInfo, StatisticsData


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

    @abstractmethod
    def statistics(self, today: date) -> StatisticsData:
        """Lange Zeiträume und Ranglisten."""


class ContentProvider(ABC):
    """Inhalte und Zustand der Website. Alle Methoden blockieren."""

    @abstractmethod
    def content(self, now: datetime) -> ContentData:
        """Beiträge, Kommentare und Zählwerte."""

    @abstractmethod
    def maintenance(self) -> MaintenanceData:
        """Version, Updates, Plugins, Theme."""

    @abstractmethod
    def site_info(self) -> SiteInfo:
        """Titel und Zeitzone."""
