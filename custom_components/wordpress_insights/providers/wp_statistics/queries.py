"""SQL für das Schema von WP Statistics 14.x. Nur SELECT. ``{p}`` = Tabellenpräfix."""

# Benötigt nur die Spalten ID, last_counter und hits.
CHECK = "SELECT `ID`, `last_counter`, `hits` FROM `{p}statistics_visitor` LIMIT 0"
DAILY = (
    "SELECT `last_counter`, COUNT(`ID`), COALESCE(SUM(`hits`), 0) FROM `{p}statistics_visitor` "
    "WHERE `last_counter` BETWEEN %s AND %s GROUP BY `last_counter`"
)

# Erweiterte Statistik
ALL_DAYS = (
    "SELECT `last_counter`, COUNT(`ID`), COALESCE(SUM(`hits`), 0) "
    "FROM `{p}statistics_visitor` GROUP BY `last_counter`"
)
SUMMARY_DAYS = (
    "SELECT `date`, `visitors`, `views` FROM `{p}statistics_summary_totals` WHERE `date` >= %s"
)
PURGED = (
    "SELECT `category`, COALESCE(SUM(`value`), 0) FROM `{p}statistics_historical` "
    "WHERE `category` IN ('visitors', 'visits') GROUP BY `category`"
)
TOP_CONTENT = (
    "SELECT c.`post_title`, SUM(s.`count`) AS total FROM `{p}statistics_pages` s "
    "JOIN `{p}ha_posts` c ON c.`ID` = s.`id` "
    "WHERE s.`type` IN ('post', 'page') AND c.`post_status` = 'publish' "
    "AND s.`date` BETWEEN %s AND %s GROUP BY c.`ID`, c.`post_title` "
    "ORDER BY total DESC, c.`ID` LIMIT 10"
)


def _breakdown(expression: str, condition: str = "1 = 1") -> str:
    return (
        f"SELECT {expression} AS name, COUNT(`ID`) AS total FROM `{{p}}statistics_visitor` "
        f"WHERE `last_counter` BETWEEN %s AND %s AND {condition} "
        "GROUP BY name ORDER BY total DESC, name LIMIT 10"
    )


BREAKDOWNS = {
    "channels": _breakdown("COALESCE(NULLIF(`source_channel`, ''), 'unassigned')"),
    "referrers": _breakdown(
        "COALESCE(NULLIF(`source_name`, ''), `referred`)", "`referred` <> ''"
    ),
    "countries": _breakdown("COALESCE(NULLIF(NULLIF(`location`, ''), '000'), 'unknown')"),
    "devices": _breakdown("COALESCE(NULLIF(`device`, ''), 'unknown')"),
    "browsers": _breakdown("COALESCE(NULLIF(`agent`, ''), 'unknown')"),
    "platforms": _breakdown("COALESCE(NULLIF(`platform`, ''), 'unknown')"),
}
EXCLUSIONS = (
    "SELECT COALESCE(`reason`, 'unknown') AS name, SUM(`count`) AS total "
    "FROM `{p}statistics_exclusions` WHERE `date` BETWEEN %s AND %s "
    "GROUP BY name ORDER BY total DESC, name"
)
