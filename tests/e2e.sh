#!/usr/bin/env bash
# Frisches Home Assistant + Wegwerf-MariaDB; räumt am Ende alles ab. Aufruf: bash tests/e2e.sh
# Prüft zuerst 0.1.0 (aus dem Git-Tag), dann das Update auf den Arbeitsstand samt docs/setup.sql.
set -u
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
IMAGE=${HA_IMAGE:-ghcr.io/home-assistant/home-assistant:2026.12.3}
OLD_REPO=${OLD_REPO:-$([ -d release/repo ] && echo release/repo || echo .)}
cleanup() { docker rm -f wpha-ha wpha-db >/dev/null 2>&1; docker network rm wpha-net >/dev/null 2>&1; rm -rf .e2e-old; }
cleanup; trap cleanup EXIT
mkdir .e2e-old && git -C "$OLD_REPO" archive v0.1.0 custom_components | tar -x -C .e2e-old || exit 1

docker network create wpha-net >/dev/null
docker run -d --name wpha-db --network wpha-net -e MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=1 mariadb:10.11 >/dev/null
for i in $(seq 60); do docker exec wpha-db healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 && break; sleep 1; done
docker exec -i wpha-db mariadb < testdb/init.sql || exit 1

docker create --name wpha-ha --network wpha-net "$IMAGE" >/dev/null || exit 1
docker cp .e2e-old/custom_components wpha-ha:/config/custom_components
docker cp tests/e2e.py wpha-ha:/tmp/e2e.py
docker start wpha-ha >/dev/null
# Ohne Internet im Container: PYMYSQL_WHEEL=<pfad zur .whl> setzen.
if [ -n "${PYMYSQL_WHEEL:-}" ]; then
  docker cp "$PYMYSQL_WHEEL" "wpha-ha:/tmp/$(basename "$PYMYSQL_WHEEL")"
  docker exec wpha-ha pip install -q --no-deps "/tmp/$(basename "$PYMYSQL_WHEEL")"
fi

# Daten relativ zu "heute" in Europe/Berlin (siehe seed.py).
TODAY=$(docker exec -e TZ=Europe/Berlin wpha-ha date +%F)
python -I tests/seed.py "$TODAY" | docker exec -i wpha-db mariadb wp_test || exit 1
docker exec wpha-db mariadb wp_test -e "
CREATE USER 'wp_ha_ro'@'%' IDENTIFIED BY 'test-only';
GRANT SELECT (ID, last_counter, hits) ON wp_test.wp_statistics_visitor TO 'wp_ha_ro'@'%';"
sql() { docker exec wpha-db mariadb -N wp_test -e "$1" | tr -d '\r'; }
VM=$(sql "SELECT COUNT(*) FROM wp_statistics_visitor WHERE last_counter BETWEEN DATE_FORMAT('$TODAY','%Y-%m-01') AND '$TODAY'")
PM=$(sql "SELECT COUNT(*) FROM wp_posts WHERE post_type='post' AND post_status='publish' AND post_date >= DATE_FORMAT('$TODAY','%Y-%m-01')")
PY=$(sql "SELECT COUNT(*) FROM wp_posts WHERE post_type='post' AND post_status='publish' AND post_date >= DATE_FORMAT('$TODAY','%Y-01-01')")
EXPECT="{\"visitors_month\": $VM, \"views_month\": $((VM * 3)), \"posts_month\": $PM, \"posts_year\": $PY, \"today\": \"$TODAY\"}"

run() { docker exec wpha-ha python /tmp/e2e.py "$1" "$EXPECT"; }
echo "=== 0.1.0 einrichten"; run old || exit 1

echo "=== Update auf den Arbeitsstand, noch ohne neue Rechte"
docker exec wpha-ha rm -rf /config/custom_components/wordpress_insights
docker cp custom_components/wordpress_insights wpha-ha:/config/custom_components/wordpress_insights
docker restart wpha-ha >/dev/null
run upgrade; rc=$?

echo "=== Setup-SQL aus der Doku"
sed -e "s/<DB>/wp_test/g" -e "s/<HA-IP>/%/g" docs/setup.sql | docker exec -i wpha-db mariadb wp_test || exit 1
sed -e "s/<DB>/wp_test/g" -e "s/<HA-IP>/%/g" docs/setup.sql | docker exec -i wpha-db mariadb wp_test || { echo "FEHLER Setup-SQL nicht wiederholbar"; rc=1; }
docker exec wpha-ha rm -f /tmp/want-comment
( for i in $(seq 240); do
    if docker exec wpha-ha test -e /tmp/want-comment 2>/dev/null; then
      sql "INSERT INTO wp_comments (comment_approved, comment_date) VALUES ('0', NOW())"
      docker exec wpha-ha rm -f /tmp/want-comment; break
    fi; sleep 1
  done ) &
run full || rc=1
kill %1 2>/dev/null

echo "=== Gesperrtes bleibt gesperrt"
denied() {
  if docker exec wpha-db mariadb -h 127.0.0.1 -u wp_ha_ro -ptest-only wp_test -e "$1" >/dev/null 2>&1; then echo "FEHLER lesbar: $1"; rc=1; else echo "OK     gesperrt: $1"; fi
}
for q in "SELECT ip FROM wp_statistics_visitor" "SELECT user_id FROM wp_statistics_visitor" "SELECT city FROM wp_statistics_visitor" \
         "SELECT option_value FROM wp_options" "SELECT user_email FROM wp_users" "SELECT post_content FROM wp_posts" \
         "SELECT comment_author_email FROM wp_comments" "DELETE FROM wp_ha_comments" "UPDATE wp_ha_options SET option_value = 'x'"; do denied "$q"; done
leak=$(docker exec wpha-db mariadb -h 127.0.0.1 -u wp_ha_ro -ptest-only -N wp_test -e "SELECT CONCAT(IFNULL(post_title,''), '') FROM wp_ha_posts WHERE post_status IN ('draft','pending') AND post_title IS NOT NULL; SELECT option_name FROM wp_ha_options WHERE option_name = 'auth_key'")
if [ -z "$leak" ]; then echo "OK     keine Entwurfstitel, keine Geheimnisse in den Sichten"; else echo "FEHLER sichtbar: $leak"; rc=1; fi

echo "--- Fehler im HA-Protokoll"
docker logs wpha-ha 2>&1 | grep -E "Traceback|Error.*wordpress_insights|pymysql\.|blocking call" | head -20
[ $rc = 0 ] && echo "=== ALLES BESTANDEN" || echo "=== FEHLGESCHLAGEN"
exit $rc
