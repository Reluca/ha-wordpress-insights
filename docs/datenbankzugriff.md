# Lesezugriff auf die WordPress-Datenbank (WP_HA, T-230)

Platzhalter: `<DB-HOST>` = Adresse des Datenbankservers, `<HA-IP>` = Adresse von Home Assistant, `<DB>` = WordPress-Datenbank, `wp_` = Tabellenpräfix.
Voraussetzung: beide Adressen sind fest vergeben (DHCP-Reservierung).

## 1. Ist die Datenbank im Netz erreichbar?

```bash
ss -ltnp | grep 3306
systemctl is-active mariadb.service mariadb.socket
grep -rn "bind.address\|skip.networking" /etc/mysql/
```

Ist `mariadb.socket` aktiv, öffnet systemd den Port auf allen Adressen; `bind-address` wirkt dann nicht. Andernfalls muss `bind-address` auf eine Netzadresse gesetzt und MariaDB neu gestartet werden.

## 2. Lese-Benutzer anlegen

Passwort nur aus Buchstaben und Ziffern (wird in SQL eingesetzt).

```bash
read -rsp "Neues Passwort: " PW; echo
mariadb <<SQL
CREATE USER 'wp_ha_ro'@'<HA-IP>' IDENTIFIED BY '$PW';
GRANT SELECT (ID, last_counter, hits) ON <DB>.wp_statistics_visitor TO 'wp_ha_ro'@'<HA-IP>';
SQL
unset PW
```

Entfernen: `DROP USER 'wp_ha_ro'@'<HA-IP>';`

Freigegeben sind nur die drei Spalten, die die Integration liest. IP, Browser und Ort bleiben gesperrt.

## 3. Prüfen (aus Home Assistant)

```bash
mariadb --skip-ssl -h <DB-HOST> -u wp_ha_ro -p <DB> -e "SELECT COUNT(ID) FROM wp_statistics_visitor"
mariadb --skip-ssl -h <DB-HOST> -u wp_ha_ro -p <DB> -e "DELETE FROM wp_statistics_visitor WHERE 1=0"
mariadb --skip-ssl -h <DB-HOST> -u wp_ha_ro -p <DB> -e "SELECT ip FROM wp_statistics_visitor LIMIT 1"
```

Erwartung: Zahl; `ERROR 1142 ... DELETE command denied`; `ERROR 1143 ... command denied ... column 'ip'`.

## Weitere Werte

Die zuschaltbaren Gruppen ab 0.2.0 brauchen zusätzliche Sichten und Rechte: [werte.md](werte.md), [setup.sql](setup.sql).

## Hinweis

Die Verbindung im Test war unverschlüsselt (`--skip-ssl`). Die Integration bietet TLS als Option (Standard aus), ohne Prüfung des Serverzertifikats.
