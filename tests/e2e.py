"""Läuft im Test-Container von e2e.sh: Onboarding, Config Flow, Sensorwerte, Fehlerfälle."""

import asyncio
import json
import sys

import aiohttp

URL = "http://localhost:8123"
CLIENT = URL + "/"
FAILED = []


def check(name, got, want):
    ok = got == want
    print(("OK    " if ok else "FEHLER"), name, "->", got, "" if ok else f"(erwartet {want})")
    if not ok:
        FAILED.append(name)


async def main():
    async with aiohttp.ClientSession() as http:
        for _ in range(180):
            try:
                async with http.get(URL + "/api/onboarding") as resp:
                    if resp.status == 200:
                        break
            except aiohttp.ClientError:
                pass
            await asyncio.sleep(1)
        body = {"client_id": CLIENT, "name": "t", "username": "t", "password": "test-only", "language": "de"}
        async with http.post(URL + "/api/onboarding/users", json=body) as resp:
            code = (await resp.json())["auth_code"]
        form = {"grant_type": "authorization_code", "code": code, "client_id": CLIENT}
        async with http.post(URL + "/auth/token", data=form) as resp:
            token = (await resp.json())["access_token"]
        head = {"Authorization": "Bearer " + token}

        async def api(method, path, data=None):
            async with http.request(method, URL + path, json=data, headers=head) as resp:
                text = await resp.text()
                try:
                    return resp.status, json.loads(text)
                except ValueError:
                    return resp.status, text

        await asyncio.sleep(10)
        good = {"name": "Testblog", "host": "wpha-db", "port": 3306, "database": "wp_test",
                "username": "wp_ha_ro", "password": "test-only", "table_prefix": "wp_",
                "time_zone": "Europe/Berlin", "ssl": False}

        async def flow(**override):
            status, step = await api("POST", "/api/config/config_entries/flow", {"handler": "wordpress_insights"})
            if status != 200:
                raise SystemExit(f"Flow nicht startbar: {status} {step}")
            _, result = await api("POST", f"/api/config/config_entries/flow/{step['flow_id']}", {**good, **override})
            if result.get("type") == "form":
                await api("DELETE", f"/api/config/config_entries/flow/{step['flow_id']}")
                return result["errors"]
            return result

        check("falsches Passwort", await flow(password="x"), {"base": "invalid_auth"})
        check("falsches Präfix", await flow(table_prefix="zz_"), {"base": "no_permission"})
        check("ungültiges Präfix", await flow(table_prefix="a`b"), {"base": "invalid_prefix"})
        check("falsche Zeitzone", await flow(time_zone="Mars/Base"), {"time_zone": "invalid_time_zone"})
        check("falscher Host", await flow(host="gibt-es-nicht"), {"base": "cannot_connect"})
        check("TLS ohne Serverunterstützung", await flow(ssl=True), {"base": "tls_unavailable"})
        created = await flow()
        check("Einrichtung", created.get("type"), "create_entry")
        again = await flow()
        check("doppelte Einrichtung", again.get("reason"), "already_configured")
        await asyncio.sleep(5)

        _, states = await api("GET", "/api/states")
        sensors = {s["entity_id"]: s for s in states if s["entity_id"].startswith("sensor.wordpress_testblog")}
        for entity_id in sorted(sensors):
            print("     ", entity_id, sensors[entity_id]["state"], sensors[entity_id]["attributes"].get("unit_of_measurement"))
        check("Anzahl Sensoren", len(sensors), 6)
        values = sorted(int(s["state"]) for s in sensors.values() if s["state"].isdigit())
        expected = json.loads(sys.argv[1])
        check("Werte", values, sorted(expected))
        history = [s["attributes"]["history"] for s in sensors.values() if "history" in s["attributes"]]
        check("Verlauf", [len(h) for h in history], [7, 7])

        entry_id = created["result"]["entry_id"]
        status, diag = await api("GET", f"/api/diagnostics/config_entry/{entry_id}")
        text = json.dumps(diag)
        check("Diagnose abrufbar", status, 200)
        check("Diagnose ohne Zugangsdaten", any(s in text for s in ("test-only", "wp_ha_ro", "wpha-db", "wp_test")), False)

        async def reconfigure(**override):
            _, step = await api("POST", "/api/config/config_entries/flow",
                                {"handler": "wordpress_insights", "entry_id": entry_id})
            data = {k: v for k, v in good.items() if k != "name"}
            _, result = await api("POST", f"/api/config/config_entries/flow/{step['flow_id']}", {**data, **override})
            return result.get("reason") or result.get("errors")

        check("Neukonfiguration mit falschem Passwort", await reconfigure(password="x"), {"base": "invalid_auth"})
        check("Neukonfiguration", await reconfigure(time_zone="Europe/Vienna"), "reconfigure_successful")
        await asyncio.sleep(5)
        _, states = await api("GET", "/api/states")
        after = [s["state"] for s in states if s["entity_id"].startswith("sensor.wordpress_testblog")]
        check("Sensoren nach Neuladen", sorted(int(v) for v in after if v.isdigit()), sorted(expected))

    print("FEHLGESCHLAGEN:" if FAILED else "Alle Prüfungen bestanden.", ", ".join(FAILED))
    sys.exit(1 if FAILED else 0)


asyncio.run(main())
