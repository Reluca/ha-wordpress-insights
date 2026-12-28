"""Tests ohne Home Assistant: Zeiträume, Summen, SQL. Aufruf: python -m unittest discover tests"""

import importlib.util
import pathlib
import sys
import unittest
from datetime import date, timedelta

BASE = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "wordpress_insights"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, BASE / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


models = load("wi_models", "core/models.py")
queries = load("wi_queries", "providers/wp_statistics/queries.py")
wp_queries = load("wi_wp_queries", "providers/wordpress/queries.py")
prefix = load("wi_prefix", "providers/prefix.py")
php = load("wi_php", "core/phpserialize.py")
seed_spec = importlib.util.spec_from_file_location("wi_seed", pathlib.Path(__file__).with_name("seed.py"))
seed = importlib.util.module_from_spec(seed_spec)
seed_spec.loader.exec_module(seed)


class SummarizeTest(unittest.TestCase):
    def test_periods(self):
        today = date(2026, 3, 10)
        days = [
            models.DayStats(today - timedelta(days=d), d % 5 + 1, (d % 5 + 1) * 2)
            for d in range(40)
        ]
        data = models.summarize(days, today)
        self.assertEqual((data.today.visitors, data.today.views), (1, 2))
        self.assertEqual((data.yesterday.visitors, data.yesterday.views), (2, 4))
        self.assertEqual((data.month_visitors, data.month_views), (30, 60))
        self.assertEqual([d.visitors for d in data.history], [2, 1, 5, 4, 3, 2, 1])

    def test_missing_days_are_zero(self):
        data = models.summarize([], date(2026, 1, 1))
        self.assertEqual(data.today.visitors, 0)
        self.assertEqual(data.month_views, 0)
        self.assertEqual(len(data.history), 7)

    def test_query_start_spans_month_and_year_change(self):
        self.assertEqual(models.query_start(date(2026, 1, 2)), date(2025, 12, 27))
        self.assertEqual(models.query_start(date(2026, 1, 20)), date(2026, 1, 1))

    def test_first_of_month(self):
        today = date(2026, 3, 1)
        days = [models.DayStats(date(2026, 2, 28), 5, 9), models.DayStats(today, 1, 1)]
        data = models.summarize(days, today)
        self.assertEqual(data.month_visitors, 1)
        self.assertEqual(data.yesterday.visitors, 5)


class PeriodTest(unittest.TestCase):
    def test_visitor_rows_win_and_purged_only_in_total(self):
        today = date(2026, 3, 10)
        visitor = [models.DayStats(today, 2, 4), models.DayStats(today - timedelta(days=1), 3, 6)]
        summary = [
            models.DayStats(today - timedelta(days=1), 999, 999),
            models.DayStats(today - timedelta(days=8), 5, 5),
            models.DayStats(today - timedelta(days=100), 7, 7),
        ]
        periods = models.build_periods(visitor, summary, (100, 200), today)
        self.assertEqual((periods["7d"].visitors, periods["7d"].previous_visitors), (5, 5))
        self.assertEqual((periods["90d"].views, periods["90d"].previous_views), (15, 7))
        self.assertEqual((periods["total"].visitors, periods["total"].views), (105, 210))
        self.assertIsNone(periods["total"].previous_visitors)


class PhpTest(unittest.TestCase):
    def test_round_trip(self):
        value = {"__class__": "stdClass", "a": 1, "b": "Ümlaut; \"x\"", "c": {0: None, 1: {}}}
        self.assertEqual(php.loads(seed.php(value)), {k: v for k, v in value.items() if k != "__class__"})
        self.assertIs(php.loads("b:1;"), True)
        self.assertEqual(php.loads("d:1.5;"), 1.5)

    def test_broken_input_is_none(self):
        for bad in (None, "", "x", "s:5:\"ab\";", "a:2:{i:0;}", "i:x;", "C:3:\"Foo\":0:{}",
                    "a:999999999:{}", "a:1:{a:0:{}i:1;}", "a:1:{i:0;" * 100):
            self.assertIsNone(php.loads(bad), bad)


class QueryTest(unittest.TestCase):
    def test_prefix_is_validated(self):
        for bad in ("wp_`; DROP TABLE x;--", "a b", "wp-", "wp_\n"):
            self.assertIsNone(prefix.PREFIX_PATTERN.match(bad))
        for good in ("x2_", "", "wp_"):
            self.assertIsNotNone(prefix.PREFIX_PATTERN.match(good))

    def test_only_select_without_personal_columns(self):
        statements = [
            value
            for module in (queries, wp_queries)
            for name, value in vars(module).items()
            if name.isupper() and isinstance(value, str)
        ] + list(queries.BREAKDOWNS.values())
        self.assertGreater(len(statements), 20)
        for sql in statements:
            self.assertTrue(sql.startswith("SELECT "), sql)
            for word in ("INSERT ", "UPDATE ", "DELETE ", "DROP ", "ALTER ", "CREATE ",
                         "`ip`", "USER_ID", "EMAIL", "COMMENT_AUTHOR", "COMMENT_CONTENT", "POST_CONTENT"):
                self.assertNotIn(word.upper(), sql.upper(), sql)

    def test_wordpress_only_through_views(self):
        for name, sql in vars(wp_queries).items():
            if name.isupper():
                self.assertIn("{p}ha_", sql, name)


if __name__ == "__main__":
    unittest.main()
