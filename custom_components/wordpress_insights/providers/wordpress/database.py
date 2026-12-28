"""Inhalte, Kommentare und Wartungsstand aus WordPress."""

from __future__ import annotations

from datetime import datetime, timedelta

from ...core import phpserialize
from ...core.models import ContentData, MaintenanceData, ScheduledPost, SiteInfo
from ...core.provider import ContentProvider
from ..mariadb import Database
from . import queries


def _dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


class WordPressProvider(ContentProvider):
    """Liest ausschließlich über die Sichten."""

    def __init__(self, database: Database) -> None:
        self._db = database

    def content(self, now: datetime) -> ContentData:
        """``now`` ist die Ortszeit der Website ohne Zeitzone."""
        day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        rows = self._db.run(
            {
                "comments": (queries.COMMENTS, None),
                "comments_today": (queries.COMMENTS_TODAY, (day, day + timedelta(days=1))),
                "posts": (queries.POSTS, None),
                "month": (queries.PUBLISHED_SINCE, (day.replace(day=1),)),
                "year": (queries.PUBLISHED_SINCE, (day.replace(month=1, day=1),)),
                "last": (queries.LAST_POST, None),
                "scheduled": (queries.SCHEDULED, None),
                "terms": (queries.TERMS, None),
                "users": (queries.USERS, None),
            }
        )
        comments = {str(status): int(n) for status, n, _ in rows["comments"]}
        posts = {(kind, status): int(n) for kind, status, n in rows["posts"]}
        terms = {taxonomy: int(n) for taxonomy, n in rows["terms"]}
        counts = {
            "comments_pending": comments.get("0", 0),
            "comments_approved": comments.get("1", 0),
            "comments_spam": comments.get("spam", 0),
            "comments_trash": comments.get("trash", 0),
            "comments_today": int(rows["comments_today"][0][0]),
            "posts_published": posts.get(("post", "publish"), 0),
            "posts_draft": posts.get(("post", "draft"), 0),
            "posts_scheduled": posts.get(("post", "future"), 0),
            "posts_pending": posts.get(("post", "pending"), 0),
            "pages_published": posts.get(("page", "publish"), 0),
            "media": sum(
                n
                for (kind, status), n in posts.items()
                if kind == "attachment" and status not in ("trash", "auto-draft")
            ),
            "categories": terms.get("category", 0),
            "tags": terms.get("post_tag", 0),
            "users": int(rows["users"][0][0]),
            "posts_month": int(rows["month"][0][0]),
            "posts_year": int(rows["year"][0][0]),
        }
        last_title, last_date = rows["last"][0] if rows["last"] else (None, None)
        return ContentData(
            counts=counts,
            scheduled=tuple(
                ScheduledPost(start, title or "") for start, title in rows["scheduled"] if start
            ),
            last_post_title=last_title,
            last_post_date=last_date,
            days_since_last_post=(
                max((now.date() - last_date.date()).days, 0) if last_date else None
            ),
            newest_pending_comment=max(
                (int(newest) for status, _, newest in rows["comments"] if str(status) == "0"),
                default=0,
            ),
        )

    def _options(self) -> dict[str, str]:
        rows = self._db.run({"options": (queries.OPTIONS, None)})["options"]
        return {name: value for name, value in rows}

    def site_info(self) -> SiteInfo:
        options = self._options()
        return SiteInfo(
            title=options.get("blogname") or None,
            time_zone=options.get("timezone_string") or None,
        )

    def maintenance(self) -> MaintenanceData:
        options = self._options()
        core = _dict(phpserialize.loads(options.get("_site_transient_update_core")))
        version = core.get("version_checked")
        core_update = core_updates = None
        if "updates" in core:
            dismissed = _dict(phpserialize.loads(options.get("dismissed_update_core")))
            offers = [
                offer.get("current")
                for offer in map(_dict, _dict(core["updates"]).values())
                if offer.get("response") == "upgrade"
                and f"{offer.get('current')}|{offer.get('locale')}" not in dismissed
            ]
            core_update = offers[0] if offers else None
            core_updates = 1 if offers else 0

        def pending(kind: str) -> int | None:
            transient = _dict(phpserialize.loads(options.get(f"_site_transient_update_{kind}")))
            if not transient:
                return None
            return len(_dict(transient.get("response")))

        plugins = phpserialize.loads(options.get("active_plugins"))
        return MaintenanceData(
            version=str(version) if version else None,
            core_update=core_update,
            core_updates=core_updates,
            plugin_updates=pending("plugins"),
            theme_updates=pending("themes"),
            active_plugins=len(plugins) if isinstance(plugins, dict) else None,
            theme=options.get("stylesheet") or None,
        )
