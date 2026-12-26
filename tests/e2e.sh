#!/usr/bin/env bash
# Frisches Home Assistant + Wegwerf-MariaDB; räumt am Ende alles ab. Aufruf: bash tests/e2e.sh
set -u
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
IMAGE=${HA_IMAGE:-ghcr.io/home-assistant/home-assistant:2026.12.3}
cleanup() { docker rm -f wpha-ha wpha-db >/dev/null 2>&1; docker network rm wpha-net >/dev/null 2>&1; }
cleanup; trap cleanup EXIT
docker network create wpha-net >/dev/null
docker run -d --name wpha-db --network wpha-net -e MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=1 mariadb:10.11 >/dev/null
for i in $(seq 60); do docker exec wpha-db healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 && break; sleep 1; done
docker exec -i wpha-db mariadb < testdb/init.sql

docker create --name wpha-ha --network wpha-net "$IMAGE" >/dev/null || exit 1
docker cp custom_components wpha-ha:/config/custom_components
docker cp tests/e2e.py wpha-ha:/tmp/e2e.py
docker start wpha-ha >/dev/null
# Ohne Internet im Container: PYMYSQL_WHEEL=<pfad zur .whl> setzen.
if [ -n "${PYMYSQL_WHEEL:-}" ]; then
  docker cp "$PYMYSQL_WHEEL" "wpha-ha:/tmp/$(basename "$PYMYSQL_WHEEL")"
  docker exec wpha-ha pip install -q --no-deps "/tmp/$(basename "$PYMYSQL_WHEEL")"
fi

# Daten relativ zu "heute" in Europe/Berlin: am Tag d davor (d % 5) + 1 Besucher mit je 3 Aufrufen.
TODAY=$(docker exec -e TZ=Europe/Berlin wpha-ha date +%F)
docker exec wpha-db mariadb wp_test -e "
DELETE FROM wp_statistics_visitor;
INSERT INTO wp_statistics_visitor (last_counter, referred, agent, platform, version, ip, user_id, hits)
SELECT DATE_SUB('$TODAY', INTERVAL d.seq DAY), '', 'a', 'o', '1', CONCAT('t-', v.seq), 0, 3
FROM seq_0_to_39 d JOIN seq_1_to_5 v ON v.seq <= (d.seq % 5) + 1;
CREATE USER 'wp_ha_ro'@'%' IDENTIFIED BY 'test-only';
GRANT SELECT (ID, last_counter, hits) ON wp_test.wp_statistics_visitor TO 'wp_ha_ro'@'%';"
MONTH=$(docker exec wpha-db mariadb -N wp_test -e "SELECT COUNT(*) FROM wp_statistics_visitor WHERE last_counter BETWEEN DATE_FORMAT('$TODAY','%Y-%m-01') AND '$TODAY'")
EXPECTED="[1, 2, $MONTH, 3, 6, $((MONTH * 3))]"

docker exec wpha-ha python /tmp/e2e.py "$EXPECTED"; rc=$?
echo "--- Fehler im HA-Protokoll"
docker logs wpha-ha 2>&1 | grep -iE "wordpress_insights|Traceback|pymysql" | grep -v "custom integration wordpress_insights which has not been tested" | head -20
exit $rc
