-- WordPress Insights: Sichten und Leserechte für die zuschaltbaren Gruppen.
-- Vor dem Ausführen ersetzen: <DB> = WordPress-Datenbank, <HA-IP> = Adresse von Home Assistant,
-- wp_ = Tabellenpräfix (kommt auch in den Sichtnamen vor).
-- Als Datenbank-Administrator ausführen (mariadb <DB> < setup.sql). Wiederholbar.
-- Voraussetzung: der Benutzer 'wp_ha_ro'@'<HA-IP>' existiert (siehe datenbankzugriff.md).

-- ===== Gruppe "Inhalte und Kommentare" =====
-- Titel nur von veröffentlichten und geplanten Einträgen; Entwürfe werden nur gezählt.
CREATE OR REPLACE SQL SECURITY DEFINER VIEW <DB>.wp_ha_posts AS
  SELECT ID, post_type, post_status, post_date,
         CASE WHEN post_status IN ('publish', 'future') THEN post_title END AS post_title
  FROM <DB>.wp_posts;
CREATE OR REPLACE SQL SECURITY DEFINER VIEW <DB>.wp_ha_comments AS
  SELECT comment_ID, comment_approved, comment_type, comment_date FROM <DB>.wp_comments;
CREATE OR REPLACE SQL SECURITY DEFINER VIEW <DB>.wp_ha_terms AS
  SELECT term_taxonomy_id, taxonomy FROM <DB>.wp_term_taxonomy;
CREATE OR REPLACE SQL SECURITY DEFINER VIEW <DB>.wp_ha_users AS
  SELECT ID FROM <DB>.wp_users;
GRANT SELECT ON <DB>.wp_ha_posts TO 'wp_ha_ro'@'<HA-IP>';
GRANT SELECT ON <DB>.wp_ha_comments TO 'wp_ha_ro'@'<HA-IP>';
GRANT SELECT ON <DB>.wp_ha_terms TO 'wp_ha_ro'@'<HA-IP>';
GRANT SELECT ON <DB>.wp_ha_users TO 'wp_ha_ro'@'<HA-IP>';

-- ===== Gruppe "Wartung" (auch für Titel und Zeitzone bei der Einrichtung) =====
-- wp_options enthält Geheimnisse: nur diese Einträge sind sichtbar, die Tabelle selbst nie freigeben.
CREATE OR REPLACE SQL SECURITY DEFINER VIEW <DB>.wp_ha_options AS
  SELECT option_name, option_value FROM <DB>.wp_options
  WHERE option_name IN (
    'blogname', 'timezone_string', 'active_plugins', 'stylesheet', 'dismissed_update_core',
    '_site_transient_update_core', '_site_transient_update_plugins', '_site_transient_update_themes');
GRANT SELECT ON <DB>.wp_ha_options TO 'wp_ha_ro'@'<HA-IP>';

-- ===== Gruppe "Erweiterte Statistik" (braucht zusätzlich die Sicht wp_ha_posts von oben) =====
-- Weiterhin gesperrt: IP, Benutzer-ID, Stadt, Region, Kennung des Browsers.
GRANT SELECT (ID, last_counter, hits, referred, agent, platform, device, location, source_channel, source_name)
  ON <DB>.wp_statistics_visitor TO 'wp_ha_ro'@'<HA-IP>';
GRANT SELECT (date, visitors, views) ON <DB>.wp_statistics_summary_totals TO 'wp_ha_ro'@'<HA-IP>';
GRANT SELECT (category, value) ON <DB>.wp_statistics_historical TO 'wp_ha_ro'@'<HA-IP>';
GRANT SELECT (date, type, id, count) ON <DB>.wp_statistics_pages TO 'wp_ha_ro'@'<HA-IP>';
GRANT SELECT (date, reason, count) ON <DB>.wp_statistics_exclusions TO 'wp_ha_ro'@'<HA-IP>';
