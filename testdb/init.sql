-- Testdatenbank WP_HA: Schema nach WP Statistics 14.17.3 (src/Service/Database/Schema/Manager.php)
-- und WordPress 7.2, gekürzt auf die relevanten Spalten plus einige gesperrte für den Rechte-Test.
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
  device varchar(180),
  location varchar(10),
  source_channel varchar(50),
  source_name varchar(100),
  city varchar(100),
  ip varchar(60) NOT NULL,
  user_id bigint(40) NOT NULL,
  hits int(11),
  UNIQUE KEY date_ip_agent (last_counter, ip, agent(50), platform(50), version(50))
);
CREATE TABLE wp_statistics_summary_totals (
  ID bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, date date NOT NULL UNIQUE,
  visitors bigint(20) NOT NULL, views bigint(20) NOT NULL);
CREATE TABLE wp_statistics_historical (
  ID bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, category varchar(25) NOT NULL,
  page_id bigint(20) NOT NULL DEFAULT 0, uri varchar(190) NOT NULL, value bigint(20) NOT NULL);
CREATE TABLE wp_statistics_pages (
  page_id bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, uri varchar(190) NOT NULL,
  type varchar(180) NOT NULL, date date NOT NULL, count int(11) NOT NULL, id int(11) NOT NULL);
CREATE TABLE wp_statistics_exclusions (
  ID bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, date date NOT NULL,
  reason varchar(180), count bigint(20) NOT NULL);

CREATE TABLE wp_posts (
  ID bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, post_type varchar(20) NOT NULL,
  post_status varchar(20) NOT NULL, post_date datetime NOT NULL, post_title text NOT NULL,
  post_content longtext NOT NULL DEFAULT '', post_password varchar(255) NOT NULL DEFAULT '');
CREATE TABLE wp_comments (
  comment_ID bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, comment_approved varchar(20) NOT NULL,
  comment_type varchar(20) NOT NULL DEFAULT 'comment', comment_date datetime NOT NULL,
  comment_author_email varchar(100) NOT NULL DEFAULT '');
CREATE TABLE wp_term_taxonomy (
  term_taxonomy_id bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, taxonomy varchar(32) NOT NULL);
CREATE TABLE wp_users (
  ID bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, user_email varchar(100) NOT NULL DEFAULT '');
CREATE TABLE wp_options (
  option_id bigint(20) NOT NULL AUTO_INCREMENT PRIMARY KEY, option_name varchar(191) NOT NULL UNIQUE,
  option_value longtext NOT NULL);

-- 40 Tage zurück; am Tag d vor dem Stichtag (d % 5) + 1 Besucher mit je 2 Aufrufen.
INSERT INTO wp_statistics_visitor (last_counter, referred, agent, platform, version, ip, user_id, hits)
SELECT DATE_SUB('2026-03-10', INTERVAL d.seq DAY), '', 'TestAgent', 'TestOS', '1', CONCAT('test-', v.seq), 0, 2
FROM seq_0_to_39 d JOIN seq_1_to_5 v ON v.seq <= (d.seq % 5) + 1;

CREATE USER 'wp_ha_ro'@'localhost';
GRANT SELECT (ID, last_counter, hits) ON wp_test.wp_statistics_visitor TO 'wp_ha_ro'@'localhost';
