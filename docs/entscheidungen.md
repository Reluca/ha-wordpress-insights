# Grundsatzentscheidungen (T-232, 2026-12-26)

Ersetzt die offenen Punkte in Abschnitt 12 des Architekturkonzepts v0.1.

| Thema | Entscheidung |
|---|---|
| Name | „WordPress Insights“, Domain `wordpress_insights`, Repository `ha-wordpress-insights` |
| Datenbankbibliothek | PyMySQL, Aufrufe über den Executor |
| Sensoren | Besucher und Seitenaufrufe je für heute, gestern, laufenden Monat (6); Intervall 5 Minuten |
| Verlauf | 7 Tage inklusive heute als Attribut am Heute-Sensor |
| Langzeitstatistik | Heute- und Monats-Sensoren mit Zustandsklasse `total_increasing`; Gestern ohne |
| Zeitzone | Einstellung bei der Einrichtung, Vorgabe Zeitzone von Home Assistant |
| Verschlüsselung | TLS optional, Standard aus |
| Lizenz | MIT |

- Die Trennung Kern / Datenquelle (Provider) bleibt. Matomo ist mit dem Namen nicht mehr vorgesehen.
- Mehrwert gegenüber der SQL-Integration von Home Assistant: kein SQL- oder Schemawissen nötig.
- Monatsbesucher sind die Summe der Tagesbesucher (siehe `schema-kennzahlen.md`); Attribut und README sagen das.

## Ergänzung für 0.2.0 (T-235)
- Neue Gruppen sind standardmäßig aus, auch bei Neueinrichtung.
- Inhalte und `wp_options` nur über Datenbank-Sichten.
- PHP-serialisierte Werte liest ein eigener Parser, der keine Objekte erzeugt.
- Kalender für geplante Beiträge umgesetzt; Benachrichtigung über eine Ereignis-Entität.
- Intervalle: Besucher und Inhalte 5 Minuten, Statistik 30 Minuten, Wartung 1 Stunde.
