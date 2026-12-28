import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sprice.api import make_handler
from sprice.engine import create_demo_engine


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(create_demo_engine()))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_health_and_dashboard_are_available(self):
        with urlopen(f"{self.base}/api/health", timeout=2) as response:
            self.assertEqual(json.loads(response.read())["status"], "ok")
            self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        with urlopen(self.base, timeout=2) as response:
            self.assertIn(b"SPRICE", response.read())

    def test_step_endpoint_advances_simulation(self):
        request = Request(f"{self.base}/api/step", data=b'{"steps":2}', headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=2) as response:
            result = json.loads(response.read())
        self.assertEqual(result["tick"], 2)

    def test_invalid_step_returns_bad_request(self):
        request = Request(f"{self.base}/api/step", data=b'{"steps":101}', headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(HTTPError) as raised:
            urlopen(request, timeout=2)
        self.assertEqual(raised.exception.code, 400)

    def test_task_creation_rejects_invalid_coordinates(self):
        request = Request(f"{self.base}/api/tasks", data=b'{"id":"OUT","x":999,"y":5}', headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(HTTPError) as raised:
            urlopen(request, timeout=2)
        self.assertEqual(raised.exception.code, 400)

    def test_task_creation_and_reset(self):
        request = Request(f"{self.base}/api/tasks", data=b'{"id":"T-NEW","x":10,"y":5,"priority":8}', headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=2) as response:
            result = json.loads(response.read())
            self.assertEqual(response.status, 201)
        self.assertEqual(result["task"]["id"], "T-NEW")
        request = Request(f"{self.base}/api/reset", data=b"", method="POST")
        with urlopen(request, timeout=2) as response:
            reset = json.loads(response.read())
        self.assertEqual(reset["tick"], 0)

    def test_analytics_endpoint_returns_versioned_metrics(self):
        with urlopen(f"{self.base}/api/analytics", timeout=2) as response:
            result = json.loads(response.read())
        self.assertEqual(result["schema_version"], 1)
        self.assertIn("utilization_percent", result["fleet"])
        self.assertIn("completion_percent", result["missions"])

    def test_event_feed_supports_a_bounded_limit(self):
        with urlopen(f"{self.base}/api/events?limit=1", timeout=2) as response:
            result = json.loads(response.read())
        self.assertLessEqual(len(result["events"]), 1)
        self.assertEqual(result["limit"], 1)

    def test_event_feed_rejects_invalid_limit(self):
        with self.assertRaises(HTTPError) as raised:
            urlopen(f"{self.base}/api/events?limit=101", timeout=2)
        self.assertEqual(raised.exception.code, 400)

    def test_task_cancellation_endpoint_returns_updated_state(self):
        create = Request(
            f"{self.base}/api/tasks",
            data=b'{"id":"T-API-CANCEL","x":10,"y":5}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(create, timeout=2) as response:
            self.assertEqual(response.status, 201)
        cancel = Request(f"{self.base}/api/tasks/T-API-CANCEL/cancel", data=b"", method="POST")
        with urlopen(cancel, timeout=2) as response:
            result = json.loads(response.read())
        self.assertEqual(result["task"]["status"], "cancelled")

    def test_cancelling_unknown_task_returns_not_found(self):
        request = Request(f"{self.base}/api/tasks/NO-SUCH-TASK/cancel", data=b"", method="POST")
        with self.assertRaises(HTTPError) as raised:
            urlopen(request, timeout=2)
        self.assertEqual(raised.exception.code, 404)

    def test_json_endpoint_rejects_non_json_content_type(self):
        request = Request(
            f"{self.base}/api/step",
            data=b'{"steps":1}',
            headers={"Content-Type": "text/plain"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as raised:
            urlopen(request, timeout=2)
        self.assertEqual(raised.exception.code, 400)

    def test_json_endpoint_rejects_oversized_body(self):
        body = b'{"padding":"' + (b"x" * 8_200) + b'"}'
        request = Request(
            f"{self.base}/api/tasks",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as raised:
            urlopen(request, timeout=2)
        self.assertEqual(raised.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
