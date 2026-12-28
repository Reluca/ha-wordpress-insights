"""SQL gegen die Sichten ``{p}ha_*`` (siehe docs/setup.sql). Nur SELECT.

Zählweise wie in der WordPress-Verwaltung; ``note``-Kommentare sind interne Notizen.
"""

COMMENTS = (
    "SELECT `comment_approved`, COUNT(*), MAX(`comment_ID`) FROM `{p}ha_comments` "
    "WHERE `comment_type` <> 'note' GROUP BY `comment_approved`"
)
COMMENTS_TODAY = (
    "SELECT COUNT(*) FROM `{p}ha_comments` WHERE `comment_type` <> 'note' "
    "AND `comment_approved` IN ('0', '1') AND `comment_date` >= %s AND `comment_date` < %s"
)
POSTS = (
    "SELECT `post_type`, `post_status`, COUNT(*) FROM `{p}ha_posts` "
    "WHERE `post_type` IN ('post', 'page', 'attachment') GROUP BY `post_type`, `post_status`"
)
PUBLISHED_SINCE = (
    "SELECT COUNT(*) FROM `{p}ha_posts` WHERE `post_type` = 'post' "
    "AND `post_status` = 'publish' AND `post_date` >= %s"
)
LAST_POST = (
    "SELECT `post_title`, `post_date` FROM `{p}ha_posts` WHERE `post_type` = 'post' "
    "AND `post_status` = 'publish' ORDER BY `post_date` DESC, `ID` DESC LIMIT 1"
)
SCHEDULED = (
    "SELECT `post_date`, `post_title` FROM `{p}ha_posts` WHERE `post_type` IN ('post', 'page') "
    "AND `post_status` = 'future' ORDER BY `post_date`, `ID` LIMIT 100"
)
TERMS = "SELECT `taxonomy`, COUNT(*) FROM `{p}ha_terms` GROUP BY `taxonomy`"
USERS = "SELECT COUNT(*) FROM `{p}ha_users`"
OPTIONS = "SELECT `option_name`, `option_value` FROM `{p}ha_options`"
