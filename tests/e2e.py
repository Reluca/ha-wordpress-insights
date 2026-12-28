"""Läuft im Test-Container von e2e.sh. Aufruf: e2e.py old|upgrade|full '<erwartete Werte als JSON>'"""

import asyncio
import json
import pathlib
import sys
from datetime import date, timedelta

import aiohttp

URL = "http://localhost:8123"
CLIENT = URL + "/"
DOMAIN = "wordpress_insights"
STATE = pathlib.Path("/tmp/e2e-state.json")
GROUPS = ("statistics", "content", "maintenance")
FAILED = []


def check(name, got, want):
    ok = got == want
    print(("OK    " if ok else "FEHLER"), name, "->", got, "" if ok else f"(erwartet {want})")
    if not ok:
        FAILED.append(name)


class HA:
    def __init__(self, http):
        self.http = http
        self.head = {}

    async def ready(self):
        for _ in range(240):
            try:
                async with self.http.get(URL + "/manifest.json") as resp:
                    if resp.status == 200:
                        await asyncio.sleep(12)
                        return
            except aiohttp.ClientError:
                pass
            await asyncio.sleep(1)
        raise SystemExit("Home Assistant startet nicht")

    async def onboard(self):
        body = {"client_id": CLIENT, "name": "t", "username": "t", "password": "test-only", "language": "de"}
        async with self.http.post(URL + "/api/onboarding/users", json=body) as resp:
            code = (await resp.json())["auth_code"]
        form = {"grant_type": "authorization_code", "code": code, "client_id": CLIENT}
        async with self.http.post(URL + "/auth/token", data=form) as resp:
            tokens = await resp.json()
        STATE.write_text(json.dumps({"refresh": tokens["refresh_token"]}))
        self.head = {"Authorization": "Bearer " + tokens["access_token"]}

    async def login(self):
        form = {"grant_type": "refresh_token", "refresh_token": json.loads(STATE.read_text())["refresh"], "client_id": CLIENT}
        async with self.http.post(URL + "/auth/token", data=form) as resp:
            self.head = {"Authorization": "Bearer " + (await resp.json())["access_token"]}

    async def api(self, method, path, data=None):
        async with self.http.request(method, URL + path, json=data, headers=self.head) as resp:
            text = await resp.text()
            try:
                return resp.status, json.loads(text)
            except ValueError:
                return resp.status, text

    async def ws(self, command, **data):
        async with self.http.ws_connect(URL + "/api/websocket") as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": self.head["Authorization"].split()[1]})
            await ws.receive_json()
            await ws.send_json({"id": 1, "type": command, **data})
            return (await ws.receive_json()).get("result")

    async def entities(self):
        """Schlüssel (Unique-ID ohne Eintrags-ID) -> (entity_id, Zustand)."""
        _, states = await self.api("GET", "/api/states")
        by_id = {s["entity_id"]: s for s in states}
        result = {}
        for item in await self.ws("config/entity_registry/list"):
            if item["platform"] == DOMAIN:
                key = item["unique_id"].split("_", 1)[1]
                result[key] = (item["entity_id"], by_id.get(item["entity_id"]), item["disabled_by"])
        return result

    async def flow(self, data):
        status, step = await self.api("POST", "/api/config/config_entries/flow", {"handler": DOMAIN})
        if status != 200:
            raise SystemExit(f"Flow nicht startbar: {status} {step}")
        _, result = await self.api("POST", f"/api/config/config_entries/flow/{step['flow_id']}", data)
        if result.get("type") == "form":
            await self.api("DELETE", f"/api/config/config_entries/flow/{step['flow_id']}")
            return result["errors"]
        return result

    async def options(self, entry_id, **values):
        _, step = await self.api("POST", "/api/config/config_entries/options/flow", {"handler": entry_id})
        _, result = await self.api("POST", f"/api/config/config_entries/options/flow/{step['flow_id']}", values)
        await asyncio.sleep(6)
        return result.get("type")

    async def reload(self, entry_id):
        await self.api("POST", f"/api/config/config_entries/entry/{entry_id}/reload")
        await asyncio.sleep(6)


GOOD = {"name": "Testblog", "host": "wpha-db", "port": 3306, "database": "wp_test", "username": "wp_ha_ro",
        "password": "test-only", "table_prefix": "wp_", "time_zone": "Europe/Berlin", "ssl": False}


def traffic_values(expect):
    return {"visitors_today": "1", "visitors_yesterday": "2", "visitors_month": str(expect["visitors_month"]),
            "views_today": "3", "views_yesterday": "6", "views_month": str(expect["views_month"])}


def states_of(entities, keys, prefix=""):
    return {key: (entities.get(prefix + key, (None, None, None))[1] or {}).get("state") for key in keys}


async def old(ha, expect):
    await ha.onboard()
    await asyncio.sleep(3)
    created = await ha.flow(GOOD)
    check("Einrichtung 0.1.0", created.get("type"), "create_entry")
    await asyncio.sleep(6)
    entities = await ha.entities()
    check("Werte 0.1.0", states_of(entities, traffic_values(expect)), traffic_values(expect))
    state = json.loads(STATE.read_text())
    state["entry_id"] = created["result"]["entry_id"]
    state["ids"] = {key: value[0] for key, value in entities.items()}
    STATE.write_text(json.dumps(state))


async def upgrade(ha, expect):
    await ha.login()
    state = json.loads(STATE.read_text())
    entities = await ha.entities()
    check("Entity-IDs unverändert", {k: v[0] for k, v in entities.items()}, state["ids"])
    check("Werte nach Update", states_of(entities, traffic_values(expect)), traffic_values(expect))

    check("Optionen speichern", await ha.options(state["entry_id"], **{g: True for g in GROUPS}), "create_entry")
    entities = await ha.entities()
    check("ohne Rechte: Besucher laufen weiter", states_of(entities, traffic_values(expect)), traffic_values(expect))
    missing = {(entities.get(k, (0, None, 0))[1] or {}).get("state") for k in
               ("statistics_visitors_7d", "content_comments_pending", "maintenance_plugin_updates")}
    check("ohne Rechte: neue Gruppen nicht verfügbar", missing, {"unavailable"})
    issues = (await ha.ws("repairs/list_issues"))["issues"]
    check("ohne Rechte: Reparaturhinweise", sorted(i["translation_key"] for i in issues if i["domain"] == DOMAIN),
          ["group_content", "group_maintenance", "group_statistics"])


async def full(ha, expect):
    await ha.login()
    state = json.loads(STATE.read_text())
    entry_id = state["entry_id"]
    today = date.fromisoformat(expect["today"])
    await ha.reload(entry_id)
    for key, (entity_id, _, disabled) in (await ha.entities()).items():
        if disabled:
            await ha.ws("config/entity_registry/update", entity_id=entity_id, disabled_by=None)
    await ha.reload(entry_id)
    entities = await ha.entities()
    check("alle Entitäten haben einen Zustand", [k for k, v in entities.items() if v[1] is None], [])
    check("Anzahl Entitäten", len(entities), 6 + 20 + 19 + 2 + 6)

    stats = {"visitors_7d": "18", "visitors_30d": "90", "visitors_90d": "130", "visitors_365d": "137",
             "visitors_total": "1120", "views_7d": "54", "views_30d": "270", "views_90d": "380",
             "views_365d": "394", "views_total": "2360", "top_today": "Alpha", "top_7d": "Beta",
             "top_30d": "Impressum", "channels": "unassigned", "referrers": "Google", "countries": "DE",
             "devices": "desktop", "browsers": "Firefox", "platforms": "Linux", "excluded_30d": "7"}
    check("Statistik", states_of(entities, stats, "statistics_"), stats)
    attrs = entities["statistics_visitors_7d"][1]["attributes"]
    check("Vorzeitraum 7 Tage", (attrs.get("previous"), attrs.get("change_percent")), (22, -18.2))
    previous = [entities[f"statistics_visitors_{p}"][1]["attributes"].get("previous") for p in ("30d", "90d", "365d")]
    check("Vorzeiträume", previous, [40, 7, 4])
    check("Rangliste 7 Tage", entities["statistics_top_7d"][1]["attributes"]["items"],
          [{"name": "Beta", "value": 9}, {"name": "Alpha", "value": 5}])

    content = {"comments_pending": "2", "comments_approved": "3", "comments_today": "2", "comments_spam": "1",
               "comments_trash": "1", "posts_published": "3", "posts_draft": "1", "posts_scheduled": "2",
               "posts_pending": "1", "pages_published": "1", "media": "2", "categories": "2", "tags": "3",
               "users": "2", "posts_month": str(expect["posts_month"]), "posts_year": str(expect["posts_year"]),
               "last_post": "Alpha", "days_since_last_post": "2"}
    check("Inhalte", states_of(entities, content, "content_"), content)
    upcoming = entities["content_next_scheduled"][1]
    check("nächster Beitrag", (upcoming["state"][:10], upcoming["attributes"]["title"]),
          (str(today + timedelta(days=1)), "Morgen"))
    calendar_id = entities["content_scheduled_posts"][0]
    _, events = await ha.api("GET", f"/api/calendars/{calendar_id}?start={today}T00:00:00Z&end={today + timedelta(days=30)}T00:00:00Z")
    check("Kalender", [e["summary"] for e in events], ["Morgen", "Spaeter"])

    maintenance = {"wordpress_version": "7.2", "core_updates": "1", "plugin_updates": "2", "theme_updates": "0",
                   "active_plugins": "3", "active_theme": "testtheme"}
    check("Wartung", states_of(entities, maintenance, "maintenance_"), maintenance)
    check("neue Core-Version", entities["maintenance_core_updates"][1]["attributes"]["new_version"], "7.3")
    issues = (await ha.ws("repairs/list_issues"))["issues"]
    check("Reparaturhinweise erledigt", [i for i in issues if i["domain"] == DOMAIN], [])

    event_id = entities["content_new_comment"][0]
    check("Ereignis noch nicht ausgelöst", entities["content_new_comment"][1]["state"], "unknown")
    pathlib.Path("/tmp/want-comment").touch()
    for _ in range(60):
        if not pathlib.Path("/tmp/want-comment").exists():
            break
        await asyncio.sleep(1)
    await ha.api("POST", "/api/services/homeassistant/update_entity", {"entity_id": event_id})
    await asyncio.sleep(12)
    fired = (await ha.entities())["content_new_comment"][1]
    check("Ereignis neuer Kommentar", (fired["attributes"].get("event_type"), fired["attributes"].get("pending")),
          ("pending_comment", 3))
    await ha.reload(entry_id)
    again = (await ha.entities())["content_new_comment"][1]
    check("kein doppeltes Ereignis nach Neuladen", again["state"], fired["state"])

    _, diag = await ha.api("GET", f"/api/diagnostics/config_entry/{entry_id}")
    text = json.dumps(diag)
    check("Diagnose ohne Zugangsdaten und Titel",
          [s for s in ("test-only", "wp_ha_ro", "wpha-db", "wp_test", "Alpha", "Morgen", "Beta", "Google", "geheim") if s in text], [])

    check("Gruppen abschalten", await ha.options(entry_id, **{g: False for g in GROUPS}), "create_entry")
    entities = await ha.entities()
    check("abgewählte Entitäten entfernt", sorted(entities), sorted(traffic_values(expect)))

    # Neue Einrichtung auf 0.2.0
    await ha.api("DELETE", f"/api/config/config_entries/entry/{entry_id}")
    check("falsches Passwort", await ha.flow({**GOOD, "password": "x"}), {"base": "invalid_auth"})
    check("falsches Präfix", await ha.flow({**GOOD, "table_prefix": "zz_"}), {"base": "no_permission"})
    check("ungültiges Präfix", await ha.flow({**GOOD, "table_prefix": "a`b"}), {"base": "invalid_prefix"})
    check("falsche Zeitzone", await ha.flow({**GOOD, "time_zone": "Mars/Base"}), {"time_zone": "invalid_time_zone"})
    check("falscher Host", await ha.flow({**GOOD, "host": "gibt-es-nicht"}), {"base": "cannot_connect"})
    check("TLS ohne Serverunterstützung", await ha.flow({**GOOD, "ssl": True}), {"base": "tls_unavailable"})
    blank = {k: v for k, v in GOOD.items() if k not in ("name", "time_zone")}
    created = await ha.flow(blank)
    check("Einrichtung ohne Name/Zeitzone", created.get("type"), "create_entry")
    check("Name aus WordPress", created.get("title"), "Mein Testblog")
    check("doppelte Einrichtung", (await ha.flow(blank)).get("reason"), "already_configured")


async def main():
    mode, expect = sys.argv[1], json.loads(sys.argv[2])
    async with aiohttp.ClientSession() as http:
        ha = HA(http)
        await ha.ready()
        await {"old": old, "upgrade": upgrade, "full": full}[mode](ha, expect)
    print(f"FEHLGESCHLAGEN ({mode}):" if FAILED else f"Bestanden ({mode}).", ", ".join(FAILED))
    sys.exit(1 if FAILED else 0)


asyncio.run(main())
