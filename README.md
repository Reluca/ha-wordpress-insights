# WordPress Insights

Home-Assistant-Integration, die Kennzahlen aus WP Statistics direkt und **ausschließlich lesend** aus der WordPress-Datenbank (MariaDB/MySQL) holt. Keine Cloud, kein Zusatzdienst.

## Sensoren
Besucher und Seitenaufrufe für heute, gestern und den laufenden Monat, aktualisiert alle 5 Minuten. Die Heute-Sensoren haben das Attribut `history` (7 Tage inklusive heute).

„Besucher diesen Monat“ ist wie in WP Statistics die **Summe der Tagesbesucher**; wer an zwei Tagen kommt, zählt zweimal.

## Voraussetzungen
- WP Statistics 14.x (getestet gegen das Schema von 14.17.3)
- Die Datenbank ist von Home Assistant aus erreichbar
- Ein eigener Datenbankbenutzer, der nur drei Spalten lesen darf:

```sql
CREATE USER 'wp_ha_ro'@'<HA-IP>' IDENTIFIED BY '<Passwort>';
GRANT SELECT (ID, last_counter, hits) ON <datenbank>.wp_statistics_visitor TO 'wp_ha_ro'@'<HA-IP>';
```

Siehe [docs/datenbankzugriff.md](docs/datenbankzugriff.md).

## Installation über den Marketplace
Ab Home Assistant 2026.11 ist HACS als „Marketplace“ eingebaut.

1. Einstellungen → Marketplace → oben rechts „Aus Link hinzufügen“.
2. `Reluca/ha-wordpress-insights` eingeben und „Hinzufügen“ wählen. Falls nach dem Typ gefragt wird: „Integration“.
3. „WordPress Insights“ in der Liste auswählen, „Installieren“ und Home Assistant neu starten.
4. Einstellungen → Geräte & Dienste → Integration hinzufügen → „WordPress Insights“.

Beim Hinzufügen kann Home Assistant eine Verbindung zu GitHub verlangen. Dafür dem angezeigten Code folgen.

Ohne Marketplace: Ordner `custom_components/wordpress_insights` in das Konfigurationsverzeichnis kopieren und neu starten.

Für jede Website ein eigener Eintrag. TLS ist optional; dabei wird das Serverzertifikat nicht geprüft.

## Tests
- `python -m unittest discover tests`
- `bash tests/e2e.sh` (Docker)

---

**English:** Home Assistant integration that reads visitor and page view figures of WP Statistics 14.x directly and read-only from the WordPress database. Install via Settings > Marketplace > Add from link (`Reluca/ha-wordpress-insights`), restart, add the integration. MIT license.
