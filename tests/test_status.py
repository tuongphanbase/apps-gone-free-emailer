"""Run: python -m unittest discover tests

Notes for the emailer dashboard: an error when every source is empty (and
no email), a warning when one scraped source fails.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_settings import load  # noqa: E402

emailer = load()


class StatusNotes(unittest.TestCase):
    def generate(self, sources, chart_state):
        cwd = os.getcwd()
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                with mock.patch.object(emailer, "SOURCES", sources), \
                        mock.patch.object(emailer, "http_get", side_effect=self.fake_get), \
                        mock.patch.object(emailer, "enrich_and_verify", side_effect=lambda apps: apps), \
                        mock.patch.object(emailer, "discover_chart_gone_free", return_value=([], chart_state)), \
                        mock.patch.object(emailer, "split_new_and_repeat", side_effect=lambda apps, st: ([], apps)), \
                        mock.patch.object(emailer, "ALWAYS_SEND", False), \
                        contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    emailer.cmd_generate()
                with open(os.path.join(emailer.EMAIL_DIR, "meta.json")) as f:
                    meta = json.load(f)
            finally:
                os.chdir(cwd)
        return out.getvalue(), meta

    @staticmethod
    def fake_get(url, attempts=1):
        if "down" in url:
            raise requests.ConnectionError("down")
        return mock.Mock(text="<html></html>", status_code=200)

    def test_every_source_empty_is_an_error(self):
        src = [{"name": "Down", "url": "https://down.example/", "parser": lambda t: []}]
        out, meta = self.generate(src, {})
        self.assertFalse(meta["send"])
        self.assertIn("::error title=bot-status::", out)

    def test_one_source_down_is_a_warning(self):
        app = {"id": "1", "name": "A"}
        src = [{"name": "Down", "url": "https://down.example/", "parser": lambda t: []},
               {"name": "Up", "url": "https://up.example/", "parser": lambda t: [app]}]
        out, _ = self.generate(src, {"seen": {}})
        self.assertIn("::warning title=bot-status::Nguồn lỗi hoặc 0 app: Down.", out)
        self.assertNotIn("::error", out)


if __name__ == "__main__":
    unittest.main()
