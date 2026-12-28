# Setting up the additional values (0.2.0 and later)

[Deutsch](werte.md)

The visitor sensors of 0.1.0 keep working unchanged. Everything else comes in three optional groups.

## 1. Grant permissions

1. Download `setup.sql` and replace `<DB>` (WordPress database), `<HA-IP>` (address of Home Assistant) and, if needed, the prefix `wp_`. Run only the sections of the groups you want. Its comments are in German; the section headers name the groups.
2. Run it on the database server as administrator: `mariadb <DB> < setup.sql`

The script creates views that expose only the required columns. Eight entries of `wp_options` are visible; the table itself stays locked.

## 2. Enable the groups

Settings → Devices & services → WordPress Insights → Configure. If a permission is missing, only that group is unavailable and a hint appears under "Repairs". Reload the integration after adding permissions. Disabled groups are removed together with their entities.

## What the groups provide

Some special values start disabled (marked *) and can be enabled on the entity.

| Group | Values | Interval |
|---|---|---|
| Extended statistics | Visitors and page views for 7, 30, 90*, 365* days and total, with the previous period (attributes `previous`, `change_percent`); most read today, 7 and 30 days; over 30 days: channel, referrer, country*, device*, browser*, operating system*, excluded hits* | 30 minutes |
| Content and comments | Comments pending, approved, today, spam*, trash*; posts published, drafts, scheduled, pending, this month, this year; pages; media*, categories*, tags*, users*; next scheduled and latest post; days since the latest post; calendar "Scheduled posts"; event "New pending comment" | 5 minutes |
| Maintenance | WordPress version, updates for core, plugins and themes; active plugins; active theme | 1 hour |

Rankings show the first place as state and the top ten in the `items` attribute.

## Good to know
- Periods include today. Visitors over several days are the sum of daily visitors.
- If old visitor rows were purged (retention setting of WP Statistics), those days come from the daily totals, so long periods can be higher than in WP Statistics.
- Update counts reflect the last check by WordPress. With an external object cache (e.g. Redis) they are not in the database and show as unknown.
- Plugin update data of commercial plugins may contain download links with licence keys. The integration only counts them, but the database user can read those entries. Protect the password and use TLS.
- Only counts are read for drafts, no titles. Comment texts, names, e-mail and IP addresses are not accessible.
- WordPress multisite is not supported.

## Example automations

Adjust the entity IDs to yours (here `blog`; Home Assistant may prefix the device area, see Developer tools → States) and replace `notify.mobile_app_phone` with your device.

```yaml
- alias: "Blog: new pending comment"
  triggers:
    - trigger: state
      entity_id: event.wordpress_blog_new_pending_comment
      not_from: unavailable
      not_to: unavailable
  actions:
    - action: notify.mobile_app_phone
      data:
        message: "{{ state_attr(trigger.entity_id, 'pending') }} comment(s) awaiting moderation."

- alias: "Blog: scheduled post goes live"
  triggers:
    - trigger: calendar
      entity_id: calendar.wordpress_blog_scheduled_posts
      event: start
  actions:
    - action: notify.mobile_app_phone
      data:
        message: "Scheduled now: {{ trigger.calendar_event.summary }}"
```
