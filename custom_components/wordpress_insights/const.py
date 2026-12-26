"""Konstanten für WordPress Insights."""

from datetime import timedelta

DOMAIN = "wordpress_insights"

CONF_DATABASE = "database"
CONF_PREFIX = "table_prefix"
CONF_TIME_ZONE = "time_zone"

DEFAULT_NAME = "Blog"
DEFAULT_PORT = 3306
DEFAULT_PREFIX = "wp_"

UPDATE_INTERVAL = timedelta(minutes=5)
