"""Konstanten für WordPress Insights."""

from datetime import timedelta

DOMAIN = "wordpress_insights"

CONF_DATABASE = "database"
CONF_PREFIX = "table_prefix"
CONF_TIME_ZONE = "time_zone"

DEFAULT_NAME = "Blog"
DEFAULT_PORT = 3306
DEFAULT_PREFIX = "wp_"

# Zuschaltbare Gruppen (Optionen). Besucherzahlen sind immer aktiv.
GROUP_TRAFFIC = "traffic"
GROUP_STATISTICS = "statistics"
GROUP_CONTENT = "content"
GROUP_MAINTENANCE = "maintenance"
OPTIONAL_GROUPS = (GROUP_STATISTICS, GROUP_CONTENT, GROUP_MAINTENANCE)

UPDATE_INTERVALS = {
    GROUP_TRAFFIC: timedelta(minutes=5),
    GROUP_CONTENT: timedelta(minutes=5),
    GROUP_STATISTICS: timedelta(minutes=30),
    GROUP_MAINTENANCE: timedelta(hours=1),
}
