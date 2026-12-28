# WordPress Insights

Home-Assistant-Integration, die Besucherzahlen aus **WP Statistics** sowie auf Wunsch Inhalte, Kommentare und Wartungsstand aus **WordPress** holt, direkt und **ausschließlich lesend** aus der Datenbank (MariaDB/MySQL). Keine Cloud, kein Zusatzdienst, kein Plugin in WordPress.

[English](#english)

## Was du bekommst

| Gruppe | Inhalt | Standard | Intervall |
|---|---|---|---|
| Besucher | Besucher und Seitenaufrufe heute, gestern, diesen Monat; 7-Tage-Verlauf als Attribut `history` | immer aktiv | 5 Minuten |
| Erweiterte Statistik | 7, 30, 90, 365 Tage und gesamt mit Vorzeitraum; meistgelesene Beiträge; Kanäle, verweisende Seiten, Länder, Geräte, Browser, Betriebssysteme; ausgeschlossene Zugriffe | aus | 30 Minuten |
| Inhalte und Kommentare | Kommentare nach Status; Beiträge, Seiten, Medien, Kategorien, Schlagwörter, Benutzer (Anzahlen); letzter und nächster geplanter Beitrag; Kalender; Ereignis bei neuem wartendem Kommentar | aus | 5 Minuten |
| Wartung | WordPress-Version, Updates für Core, Plugins und Themes, aktive Plugins, aktives Theme | aus | 1 Stunde |

Einzelheiten, Attribute und **Beispiel-Automationen:** [docs/werte.md](docs/werte.md)

## Voraussetzungen
- Home Assistant 2026.11 oder neuer
- WordPress mit WP Statistics 14.x (getestet mit WordPress 7.2 und WP Statistics 14.17.3), keine Multisite
- Die Datenbank ist von Home Assistant aus erreichbar
- Ein eigener Datenbankbenutzer nur mit Leserechten

## Installation
Ab Home Assistant 2026.11 ist HACS als „Marketplace“ eingebaut.

1. Einstellungen → Marketplace → oben rechts „Aus Link hinzufügen“.
2. `Reluca/ha-wordpress-insights` eingeben und „Hinzufügen“ wählen. Falls nach dem Typ gefragt wird: „Integration“.
3. „WordPress Insights“ auswählen, „Installieren“ und Home Assistant neu starten.

Beim Hinzufügen kann Home Assistant eine Verbindung zu GitHub verlangen. Ohne Marketplace: Ordner `custom_components/wordpress_insights` in das Konfigurationsverzeichnis kopieren und neu starten.

## Einrichtung

**1. Datenbankbenutzer anlegen** (für die Besucher-Sensoren reichen drei Spalten):

```sql
CREATE USER 'wp_ha_ro'@'<HA-IP>' IDENTIFIED BY '<Passwort>';
GRANT SELECT (ID, last_counter, hits) ON <datenbank>.wp_statistics_visitor TO 'wp_ha_ro'@'<HA-IP>';
```

Netzwerkzugriff auf die Datenbank einrichten und prüfen: [docs/datenbankzugriff.md](docs/datenbankzugriff.md)

**2. Integration hinzufügen:** Einstellungen → Geräte & Dienste → Integration hinzufügen → „WordPress Insights“. Name und Zeitzone dürfen leer bleiben. Für jede Website ein eigener Eintrag.

**3. Zusätzliche Werte (optional):** [docs/setup.sql](docs/setup.sql) mit deinen Werten auf dem Datenbankserver ausführen, dann beim Eintrag auf „Konfigurieren“ und die Gruppen einschalten. Anleitung: [docs/werte.md](docs/werte.md)

## Update von 0.1.x
Aktualisieren und neu starten. Die bisherigen Sensoren behalten Namen, IDs und Werte; neue Gruppen sind ausgeschaltet. Neue Datenbankrechte brauchst du nur für die Gruppen, die du einschaltest.

## Datenschutz und Sicherheit
- Nur `SELECT`. Die Integration ändert nichts in WordPress.
- IP-Adressen, Benutzer-IDs, Namen, E-Mail-Adressen, Kommentartexte und Beitragsinhalte sind für den Datenbankbenutzer gesperrt.
- WordPress-Tabellen werden nur über Sichten mit festen Spalten gelesen; aus `wp_options` sind acht Einträge sichtbar.
- Von Entwürfen nur Anzahlen, keine Titel.
- Diagnosedaten enthalten weder Zugangsdaten noch Titel.
- TLS ist optional; dabei wird das Serverzertifikat nicht geprüft.

## Fehlerbehebung

| Beobachtung | Ursache und Abhilfe |
|---|---|
| „Dem Datenbankbenutzer fehlt das nötige Leserecht“ | Rechte oder Tabellenpräfix prüfen. |
| Eine Gruppe ist nicht verfügbar, Hinweis unter „Reparaturen“ | Abschnitt der Gruppe aus `setup.sql` ausführen, dann die Integration neu laden. |
| WordPress-Version und Updates sind „unbekannt“ | Die Seite nutzt einen externen Objekt-Cache (z. B. Redis); WordPress speichert diese Werte dann nicht in der Datenbank. Die vier Entitäten deaktivieren. |
| Zahlen weichen um einen Tag ab | Zeitzone in „Neu konfigurieren“ auf die der WordPress-Seite stellen. |
| Lange Zeiträume höher als in WP Statistics | Gelöschte Altdaten werden aus den Tagessummen ergänzt. |

„Besucher diesen Monat“ und längere Zeiträume sind wie in WP Statistics die **Summe der Tagesbesucher**; wer an zwei Tagen kommt, zählt zweimal.

## Entwicklung
- `python -m unittest discover tests`
- `bash testdb/test.sh` (Docker): Abfrage und Spaltenrechte
- `bash tests/e2e.sh` (Docker): Update von 0.1.0, alle Werte, Rechtesperren

---

## English

Home Assistant integration that reads visitor figures of **WP Statistics** and, optionally, content, comments and maintenance state of **WordPress**, directly and **read-only** from the database (MariaDB/MySQL). No cloud, no extra service, no WordPress plugin.

| Group | Content | Default | Interval |
|---|---|---|---|
| Visitors | Visitors and page views today, yesterday, this month; 7-day history | always on | 5 min |
| Extended statistics | 7, 30, 90, 365 days and total with previous period; most read posts; channels, referrers, countries, devices, browsers, operating systems; excluded hits | off | 30 min |
| Content and comments | Comments by status; counts of posts, pages, media, terms, users; latest and next scheduled post; calendar; event for new pending comments | off | 5 min |
| Maintenance | WordPress version, core, plugin and theme updates, active plugins and theme | off | 1 h |

**Requirements:** Home Assistant 2026.11+, WP Statistics 14.x (tested with WordPress 7.2 and WP Statistics 14.17.3), no multisite, a reachable database and a read-only database user.

**Install:** Settings → Marketplace → Add from link → `Reluca/ha-wordpress-insights`, install, restart. Then add the integration under Settings → Devices & services. Basic sensors need `SELECT (ID, last_counter, hits)` on `wp_statistics_visitor`; optional groups need [docs/setup.sql](docs/setup.sql) and are enabled via "Configure".

**Details, permissions, privacy, limitations and example automations:** [docs/values.en.md](docs/values.en.md)

**Upgrading from 0.1.x:** update and restart; existing sensors keep their IDs and values, new groups stay off.

**Note:** with an external object cache (e.g. Redis) WordPress version and update counts are not stored in the database and show as unknown.

MIT license.
