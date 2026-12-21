"""Run: python -m unittest discover tests

The bot's page parsers and App Store calls, run against saved copies of the
real pages (tests/fixtures/sources/). See tests/source_samples.py.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import source_samples  # noqa: E402
from test_settings import load  # noqa: E402

emailer = load()


def source_page(name):
    def fetch(m):
        apps = []
        for source in m.SOURCES:
            if source["name"] == name:
                apps += source["parser"](m.http_get(source["url"], attempts=2).text)
        return apps
    return fetch


def chart_and_lookup(m):
    ids = m.fetch_top_paid_ids()
    return ids, m.lookup_apps(ids[:5])


# Name -> what to fetch. tools/capture_sources.py runs these live.
CHECKS = {
    "iGeeksBlog page": source_page("iGeeksBlog"),
    "AppDovo pages": source_page("AppDovo"),
    "App Store top-paid chart and lookup": chart_and_lookup,
}


class SavedSources(source_samples.SampleTestCase):
    module = emailer
    checks = CHECKS

    def assert_apps(self, apps):
        self.assertGreaterEqual(len(apps), 1, "the page gave no apps")
        for app in apps:
            self.assertRegex(app["id"], r"^\d{6,12}$")
            self.assertTrue(app["name"].strip(), app)
            self.assertNotEqual(app["name"], "Unknown app")

    def test_igeeksblog(self):
        self.assert_apps(self.run_check("iGeeksBlog page"))

    def test_appdovo(self):
        self.assert_apps(self.run_check("AppDovo pages"))

    def test_chart_and_lookup(self):
        ids, records = self.run_check("App Store top-paid chart and lookup")
        self.assertGreaterEqual(len(ids), 50, "the chart gave too few apps")
        self.assertGreaterEqual(len(records), 3, "the lookup found too few apps")
        for app_id, rec in records.items():
            self.assertIn(app_id, ids[:5])
            self.assertTrue(rec["name"] and rec["name"] != "Unknown app")
            self.assertIsInstance(rec["price"], float)
            self.assertTrue(rec["url"].startswith("https://apps.apple.com/"))


if __name__ == "__main__":
    unittest.main()
