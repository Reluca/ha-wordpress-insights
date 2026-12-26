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


class QueryTest(unittest.TestCase):
    def test_prefix_is_validated(self):
        for bad in ("wp_`; DROP TABLE x;--", "a b", "wp-", "wp_\n"):
            with self.assertRaises(ValueError):
                queries.visitor_table(bad)
        self.assertEqual(queries.visitor_table("x2_"), "x2_statistics_visitor")
        self.assertEqual(queries.visitor_table(""), "statistics_visitor")

    def test_only_select(self):
        for sql in (queries.check_query("wp_"), queries.daily_query("wp_")):
            self.assertTrue(sql.startswith("SELECT "))
            for word in ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE"):
                self.assertNotIn(word, sql.upper())


if __name__ == "__main__":
    unittest.main()
