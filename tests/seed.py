"""Erzeugt künstliche Testdaten relativ zu einem Stichtag als SQL. Aufruf: python seed.py JJJJ-MM-TT"""

import sys
from datetime import date, timedelta


def php(value):
    """Wert wie PHPs serialize(); dicts mit "__class__" werden zu Objekten."""
    if value is None:
        return "N;"
    if isinstance(value, int):
        return f"i:{value};"
    if isinstance(value, str):
        return f's:{len(value.encode())}:"{value}";'
    items = {k: v for k, v in value.items() if k != "__class__"}
    body = "".join(php(k) + php(v) for k, v in items.items())
    if name := value.get("__class__"):
        return f'O:{len(name)}:"{name}":{len(items)}:{{{body}}}'
    return f"a:{len(items)}:{{{body}}}"


def build(today):
    def day(offset):
        return f"'{today - timedelta(days=offset)}'"

    def at(offset, clock="12:00:00"):
        return f"'{today - timedelta(days=offset)} {clock}'"

    def quote(text):
        return "'" + text.replace("\\", "\\\\").replace("'", "''") + "'"

    core = {
        "__class__": "stdClass",
        "updates": {0: {"__class__": "stdClass", "response": "upgrade", "current": "7.3", "locale": "de_DE"}},
        "version_checked": "7.2",
    }
    plugins = {
        "__class__": "stdClass",
        "response": {"a/a.php": {"__class__": "stdClass", "slug": "a"}, "b/b.php": {"__class__": "stdClass", "slug": "b"}},
    }
    themes = {"__class__": "stdClass", "response": {}}
    options = {
        "blogname": "Mein Testblog",
        "timezone_string": "Europe/Berlin",
        "active_plugins": php({0: "a/a.php", 1: "b/b.php", 2: "c/c.php"}),
        "stylesheet": "testtheme",
        "_site_transient_update_core": php(core),
        "_site_transient_update_plugins": php(plugins),
        "_site_transient_update_themes": php(themes),
        "auth_key": "geheim-darf-nie-sichtbar-sein",
    }
    sql = [
        "DELETE FROM wp_statistics_visitor;",
        # Besucher 1 kommt über Google, 1 und 2 aus Deutschland, Besucher 1 mit Chrome.
        "INSERT INTO wp_statistics_visitor (last_counter, referred, agent, platform, version, device, location,"
        " source_channel, source_name, city, ip, user_id, hits)"
        f" SELECT DATE_SUB({day(0)}, INTERVAL d.seq DAY), IF(v.seq = 1, 'google.com', ''),"
        " IF(v.seq = 1, 'Chrome', 'Firefox'), 'Linux', '1', 'desktop', IF(v.seq <= 2, 'DE', ''),"
        " IF(v.seq = 1, 'search', NULL), IF(v.seq = 1, 'Google', NULL), 'geheim', CONCAT('t-', v.seq), 0, 3"
        " FROM seq_0_to_39 d JOIN seq_1_to_5 v ON v.seq <= (d.seq % 5) + 1;",
        "INSERT INTO wp_statistics_summary_totals (date, visitors, views) VALUES"
        f" ({day(1)}, 999, 999), ({day(50)}, 10, 20), ({day(100)}, 7, 14), ({day(400)}, 4, 8);",
        "INSERT INTO wp_statistics_historical (category, uri, value) VALUES"
        " ('visitors', 'v', 1000), ('visits', 'h', 2000), ('uri', '/x', 5);",
        "INSERT INTO wp_statistics_pages (uri, type, date, count, id) VALUES"
        f" ('/a', 'post', {day(0)}, 5, 1), ('/b', 'post', {day(3)}, 9, 2),"
        f" ('/i', 'page', {day(20)}, 30, 4), ('/g', 'post', {day(0)}, 100, 3);",
        "INSERT INTO wp_statistics_exclusions (date, reason, count) VALUES"
        f" ({day(0)}, 'robot', 4), ({day(2)}, 'robot', 3), ({day(40)}, 'robot', 100);",
        "INSERT INTO wp_posts (ID, post_type, post_status, post_date, post_title) VALUES"
        f" (1, 'post', 'publish', {at(2)}, 'Alpha'), (2, 'post', 'publish', {at(10)}, 'Beta'),"
        f" (3, 'post', 'draft', {at(1)}, 'Gamma-Entwurf'), (4, 'page', 'publish', {at(300)}, 'Impressum'),"
        f" (5, 'post', 'publish', {at(400)}, 'Alt'), (6, 'post', 'pending', {at(1)}, 'Pruefen'),"
        f" (7, 'post', 'future', {at(-1, '10:00:00')}, 'Morgen'), (8, 'post', 'future', {at(-5)}, 'Spaeter'),"
        f" (9, 'attachment', 'inherit', {at(1)}, 'b1'), (10, 'attachment', 'inherit', {at(1)}, 'b2'),"
        f" (11, 'attachment', 'trash', {at(1)}, 'b3');",
        "INSERT INTO wp_comments (comment_approved, comment_type, comment_date) VALUES"
        f" ('0', 'comment', {at(0, '00:00:01')}), ('0', 'comment', {at(3)}), ('1', 'comment', {at(0, '00:00:02')}),"
        f" ('1', 'comment', {at(5)}), ('1', 'pingback', {at(9)}), ('spam', 'comment', {at(0)}),"
        f" ('trash', 'comment', {at(4)}), ('0', 'note', {at(0)});",
        "INSERT INTO wp_term_taxonomy (taxonomy) VALUES ('category'), ('category'), ('post_tag'), ('post_tag'),"
        " ('post_tag'), ('nav_menu');",
        "INSERT INTO wp_users (user_email) VALUES ('a@example.invalid'), ('b@example.invalid');",
        "INSERT INTO wp_options (option_name, option_value) VALUES "
        + ", ".join(f"({quote(k)}, {quote(v)})" for k, v in options.items())
        + ";",
    ]
    return "\n".join(sql)


if __name__ == "__main__":
    print(build(date.fromisoformat(sys.argv[1])))
