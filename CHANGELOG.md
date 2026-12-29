# Changelog

## Unveröffentlicht
- Doku: Installation über die Suche im Marketplace beschrieben (im HACS-Standard enthalten, T-258)

## 0.2.0 – 2026-12-28
- Drei zuschaltbare Gruppen (Optionen): erweiterte Statistik, Inhalte und Kommentare, Wartung (T-235)
- Kalender der geplanten Beiträge, Ereignis für neue wartende Kommentare, Reparaturhinweis bei fehlenden Rechten
- Name und Zeitzone können bei der Einrichtung aus WordPress übernommen werden
- `docs/setup.sql` (Sichten und Rechte), Doku deutsch und englisch mit Beispiel-Automationen
- Manifest: Kategorien für den Marketplace
- README neu aufgebaut (Werte, Einrichtung, Datenschutz, Fehlerbehebung)
- Bekannte Einschränkung: mit externem Objekt-Cache (z. B. Redis) sind WordPress-Version und Updates unbekannt
- Bestehende Einrichtungen aus 0.1.x laufen unverändert weiter

## 0.1.1 – 2026-12-28
- Doku: Installation über den Home-Assistant-Marketplace (früher HACS) beschrieben
- CI: HACS-Prüfung ohne Ausnahmen (Voraussetzung für die Aufnahme in den Marketplace, T-249)

## 0.1.0 – 2026-12-26
- Icon der Integration (hell und dunkel, `brand/`, T-242)
- Integration „WordPress Insights“ 0.1.0: Einrichtung über die Oberfläche, erneute Anmeldung, Neukonfiguration, sechs Sensoren mit 7-Tage-Verlauf, Diagnose ohne Zugangsdaten, optionale TLS-Verbindung (T-233, T-238)
- README, Lizenz (MIT), HACS-Metadaten, Tests
- Doku: Lesezugriff auf die WordPress-Datenbank einrichten und prüfen (`docs/datenbankzugriff.md`, T-230)
- Doku: Schema und Kennzahlen von WP Statistics 14.17.3 (`docs/schema-kennzahlen.md`) und Testdatenbank (`testdb/`, T-231)
- Doku: Grundsatzentscheidungen (`docs/entscheidungen.md`, T-232)
