#!/usr/bin/env bash
# Startet eine Wegwerf-MariaDB, lädt init.sql und prüft Abfrage und Spaltenrechte. Aufruf: bash testdb/test.sh
set -u
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")"
NAME=wpha-testdb
docker rm -f $NAME >/dev/null 2>&1
docker run -d --name $NAME -e MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=1 mariadb:10.11 >/dev/null || exit 1
trap 'docker rm -f $NAME >/dev/null' EXIT
for i in $(seq 60); do
  docker exec $NAME healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 && break
  sleep 1
done
docker exec -i $NAME mariadb < init.sql || exit 1

ro() { docker exec $NAME mariadb -u wp_ha_ro -N -B wp_test -e "$1" 2>&1; }
fail=0
check() { if [ "$2" = "$3" ]; then echo "OK   $1: $2"; else echo "FEHLER $1: erwartet '$3', bekam '$2'"; fail=1; fi; }
sum() { ro "SELECT CONCAT(COUNT(ID), '/', SUM(hits)) FROM wp_statistics_visitor WHERE last_counter BETWEEN '$1' AND '$2'"; }

check "heute (Besucher/Aufrufe)"  "$(sum 2026-03-10 2026-03-10)" "1/2"
check "gestern"                   "$(sum 2026-03-09 2026-03-09)" "2/4"
check "laufender Monat"           "$(sum 2026-03-01 2026-03-10)" "30/60"
check "Verlauf: Zeilen"           "$(ro "SELECT last_counter, COUNT(ID), SUM(hits) FROM wp_statistics_visitor WHERE last_counter BETWEEN '2026-03-04' AND '2026-03-10' GROUP BY last_counter" | wc -l | tr -d ' ')" "7"
check "IP-Spalte gesperrt"        "$(ro "SELECT ip FROM wp_statistics_visitor LIMIT 1" | grep -o 'ERROR 1143' )" "ERROR 1143"
check "Schreiben gesperrt"        "$(ro "DELETE FROM wp_statistics_visitor WHERE 1=0" | grep -o 'ERROR 1142')" "ERROR 1142"
exit $fail
