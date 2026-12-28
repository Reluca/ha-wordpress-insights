# Zusätzliche Werte einrichten (ab 0.2.0)

[English](values.en.md)

Die Besucher-Sensoren aus 0.1.0 laufen ohne Änderung weiter. Alles Weitere ist in drei Gruppen zuschaltbar.

## 1. Rechte vergeben

1. `setup.sql` herunterladen und darin `<DB>` (WordPress-Datenbank), `<HA-IP>` (Adresse von Home Assistant) und bei Bedarf das Präfix `wp_` ersetzen. Nur die Abschnitte der Gruppen ausführen, die du nutzen willst.
2. Auf dem Datenbankserver als Administrator ausführen: `mariadb <DB> < setup.sql`

Das SQL legt Sichten an, die nur die nötigen Spalten zeigen. Aus `wp_options` sind acht Einträge sichtbar, die Tabelle selbst bleibt gesperrt.

## 2. Gruppen einschalten

Einstellungen → Geräte & Dienste → WordPress Insights → Konfigurieren. Fehlt für eine Gruppe ein Recht, ist nur sie nicht verfügbar, und unter „Reparaturen“ steht ein Hinweis. Nach dem Nachtragen der Rechte die Integration neu laden. Abgeschaltete Gruppen werden mit ihren Entitäten entfernt.

## Was die Gruppen liefern

Einige Spezialwerte sind zunächst deaktiviert (mit * markiert) und lassen sich bei der Entität einschalten.

| Gruppe | Werte | Intervall |
|---|---|---|
| Erweiterte Statistik | Besucher und Aufrufe über 7, 30, 90*, 365* Tage und gesamt, mit Vorzeitraum (Attribute `previous`, `change_percent`); meistgelesen heute, 7 und 30 Tage; über 30 Tage: Kanal, verweisende Seite, Land*, Gerät*, Browser*, Betriebssystem*, ausgeschlossene Zugriffe* | 30 Minuten |
| Inhalte und Kommentare | Kommentare wartend, freigegeben, heute, Spam*, Papierkorb*; Beiträge veröffentlicht, Entwürfe, geplant, ausstehend, diesen Monat, dieses Jahr; Seiten; Medien*, Kategorien*, Schlagwörter*, Benutzer*; nächster geplanter und letzter Beitrag; Tage seit dem letzten Beitrag; Kalender „Geplante Beiträge“; Ereignis „Neuer Kommentar wartet“ | 5 Minuten |
| Wartung | WordPress-Version, Updates für Core, Plugins und Themes; aktive Plugins; aktives Theme | 1 Stunde |

Ranglisten zeigen den ersten Platz als Zustand und die ersten zehn im Attribut `items`.

## Gut zu wissen
- Zeiträume zählen heute mit. Besucher mehrerer Tage sind die Summe der Tagesbesucher.
- Sind alte Besucherzeilen gelöscht (Aufbewahrung in WP Statistics), kommen ihre Tage aus den Tagessummen. Lange Zeiträume können dann höher sein als die Anzeige in WP Statistics.
- Update-Zahlen sind der Stand der letzten Prüfung durch WordPress. Nutzt die Seite einen externen Objekt-Cache (z. B. Redis), stehen sie nicht in der Datenbank und sind unbekannt.
- Die Daten zu Plugin-Updates können bei Bezahl-Plugins Download-Links mit Lizenzschlüssel enthalten. Die Integration zählt nur, der Datenbankbenutzer kann diese Einträge aber lesen. Passwort entsprechend schützen, TLS nutzen.
- Von Entwürfen werden nur Anzahlen gelesen, keine Titel. Kommentartexte, Namen, E-Mail- und IP-Adressen sind nicht zugänglich.
- WordPress-Multisite wird nicht unterstützt.

## Beispiel-Automationen

Entitäts-IDs an deine anpassen (hier `blog`; je nach Home Assistant steht der Bereich des Geräts davor, die IDs zeigt Entwicklerwerkzeuge → Zustände), `notify.mobile_app_handy` durch dein Gerät ersetzen.

```yaml
- alias: "Blog: neuer Kommentar wartet"
  triggers:
    - trigger: state
      entity_id: event.wordpress_blog_new_pending_comment
      not_from: unavailable
      not_to: unavailable
  actions:
    - action: notify.mobile_app_handy
      data:
        message: "{{ state_attr(trigger.entity_id, 'pending') }} Kommentar(e) warten auf Freigabe."

- alias: "Blog: Updates verfügbar"
  triggers:
    - trigger: numeric_state
      entity_id: sensor.wordpress_blog_plugin_updates
      above: 0
  actions:
    - action: notify.mobile_app_handy
      data:
        message: "{{ trigger.to_state.state }} Plugin-Updates für den Blog."

- alias: "Blog: geplanter Beitrag geht online"
  triggers:
    - trigger: calendar
      entity_id: calendar.wordpress_blog_scheduled_posts
      event: start
  actions:
    - action: notify.mobile_app_handy
      data:
        message: "Jetzt geplant: {{ trigger.calendar_event.summary }}"
```
