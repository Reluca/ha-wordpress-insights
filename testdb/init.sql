-- Testdatenbank WP_HA: Schema nach WP Statistics 14.17.3 (src/Service/Database/Schema/Manager.php),
-- gekürzt auf die für die Abfragen relevanten Spalten plus zwei personenbezogene Spalten für den Rechte-Test.
-- Daten sind vollständig künstlich. Stichtag der Testdaten: 2026-03-10.
CREATE DATABASE wp_test;
USE wp_test;

CREATE TABLE wp_statistics_visitor (
  ID bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY,
  last_counter date NOT NULL,
  referred text NOT NULL,
  agent varchar(180) NOT NULL,
  platform varchar(180),
  version varchar(180),
  ip varchar(60) NOT NULL,
  user_id bigint(40) NOT NULL,
  hits int(11),
  UNIQUE KEY date_ip_agent (last_counter, ip, agent(50), platform(50), version(50))
);

-- 40 Tage zurück; am Tag d vor dem Stichtag (d % 5) + 1 Besucher mit je 2 Aufrufen.
INSERT INTO wp_statistics_visitor (last_counter, referred, agent, platform, version, ip, user_id, hits)
SELECT DATE_SUB('2026-03-10', INTERVAL d.seq DAY), '', 'TestAgent', 'TestOS', '1', CONCAT('test-', v.seq), 0, 2
FROM seq_0_to_39 d JOIN seq_1_to_5 v ON v.seq <= (d.seq % 5) + 1;

CREATE USER 'wp_ha_ro'@'localhost';
GRANT SELECT (ID, last_counter, hits) ON wp_test.wp_statistics_visitor TO 'wp_ha_ro'@'localhost';
