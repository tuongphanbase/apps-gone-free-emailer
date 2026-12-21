"""Run: python -m unittest discover tests

http_get retries a transient failure when asked to, and never retries a
client error such as 404.
"""
import os
import sys
import unittest
from unittest import mock

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_settings import load  # noqa: E402

emailer = load()


def response(status):
    resp = requests.Response()
    resp.status_code = status
    resp._content = b"ok"
    return resp


class HttpGetRetry(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(emailer.time, "sleep")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_retries_when_asked(self):
        with mock.patch.object(emailer.requests, "get",
                               side_effect=[requests.exceptions.ConnectionError("reset"), response(200)]) as get:
            self.assertEqual(emailer.http_get("https://example.invalid/", attempts=2).status_code, 200)
        self.assertEqual(get.call_count, 2)

    def test_single_attempt_by_default(self):
        with mock.patch.object(emailer.requests, "get", return_value=response(502)) as get:
            with self.assertRaises(requests.exceptions.HTTPError):
                emailer.http_get("https://example.invalid/")
        self.assertEqual(get.call_count, 1)

    def test_404_not_retried(self):
        with mock.patch.object(emailer.requests, "get", return_value=response(404)) as get:
            with self.assertRaises(requests.exceptions.HTTPError):
                emailer.http_get("https://example.invalid/", attempts=3)
        self.assertEqual(get.call_count, 1)


if __name__ == "__main__":
    unittest.main()
