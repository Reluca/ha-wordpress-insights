# Schema und Kennzahlen, WP Statistics 14.17.3 (T-231)

Grundlage: Quellcode des Plugins von wordpress.org. Abgleich mit der Anzeige der echten Installation: heute, gestern und laufender Monat stimmen überein (geprüft vom Projektinhaber, 2026-12-26).

## Kennzahlen für Version 0.1.0

Alles kommt aus `wp_statistics_visitor`, Spalten `ID`, `last_counter` (Datum), `hits`.

| Kennzahl | Definition |
|---|---|
| Besucher eines Tages | Anzahl Zeilen mit diesem `last_counter` (eine Zeile je Tag und IP/Browser/System/Version) |
| Seitenaufrufe eines Tages | `SUM(hits)` dieser Zeilen |
| Monat, Verlauf | Summe der Tageswerte; Tage ohne Zeilen = 0 |

So rechnet auch die Traffic-Übersicht des Plugins ohne Filter (`SummaryChartDataProvider` → `VisitorsModel::getVisitorsHits`). Historische Werte kommen nur bei „Gesamt“ dazu.

- **Monatsbesucher** sind die Summe der Tagesbesucher. Wiederkehrer zählen je Tag erneut. Bei gehashten IPs (Tages-Salt) ist ein eindeutiger Monatswert nicht ermittelbar. Name/Attribut sollte das sagen.
- **Besuche/Sitzungen** gibt es in dieser Abfrage nicht.
- „Letzte 7 Tage“ im Plugin schließt heute aus. Ob unser Verlauf heute enthält: T-232.

## Abfrage

```sql
SELECT last_counter, COUNT(ID) AS besucher, SUM(hits) AS aufrufe
FROM wp_statistics_visitor
WHERE last_counter BETWEEN :von AND :bis   -- von = min(Monatsanfang, heute - 6)
GROUP BY last_counter;
```

Eine Abfrage liefert heute, gestern, Monat und Verlauf. Der Index `date_ip_agent` beginnt mit `last_counter`.

## Rechte

```sql
GRANT SELECT (ID, last_counter, hits) ON <DB>.wp_statistics_visitor TO 'wp_ha_ro'@'<HA-IP>';
```

IP, Browser, Ort und Benutzer-ID bleiben gesperrt. Die Tabellenrechte aus T-230 (`pages`, `summary_totals`, `historical`) braucht Version 0.1.0 nicht.

## Weitere Befunde

- **Zeitzone:** `last_counter` ist in der WordPress-Zeitzone gespeichert. „Heute“ darf nicht aus `CURDATE()` des DB-Servers kommen. Quelle festlegen: T-232.
- **Aufbewahrung:** Standardwert 180 Tage (`schedule_dbmaint_days`), danach werden Besucherzeilen gelöscht. Monat und 7 Tage sind davon nicht betroffen, solange der Wert über 31 liegt. Längere Zeiträume später über `summary_totals` (Tageswerte, ohne heute).
- **Andere Tabellen:** `pages` zählt Aufrufe je URI (für Top-Seiten); `summary_totals` wird täglich für den Vortag geschrieben.

## Test

`bash testdb/test.sh` (Docker): künstliche Daten, prüft Werte, Spaltensperre und Schreibsperre.

## Erweiterungen in 0.2.0 (T-235)

Grundlage: Quellcode WP Statistics 14.17.3 und WordPress 7.2.

| Kennzahl | Definition |
|---|---|
| 7/30/90/365 Tage | inklusive heute (`DateRange`); Vorzeitraum gleich lang direkt davor |
| Tageswert | Besucherzeilen; sind sie gelöscht, `statistics_summary_totals` |
| Gesamt | vorhandene Besucherzeilen + `statistics_historical` (`visitors`, `visits`), in die das Löschen verschiebt |
| Meistgelesen | `statistics_pages`, Typen `post` und `page`, nur veröffentlichte |
| Kommentare | wie `get_comment_count`: `0` wartend, `1` freigegeben, `spam`, `trash`; ohne Typ `note` |
| Updates | serialisierte Site-Transients; Core: Angebote mit `response = upgrade`, ohne ausgeblendete |
