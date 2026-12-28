import unittest
from dataclasses import asdict
import json
import socket
import threading
import time
import urllib.request
import urllib.error
import uvicorn
from research import generate, split
from experiment import fit, evaluate, breakdown
from service import app


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle, cls.selection = fit()
        cls.rows = generate("validation")

    def test_holdout_guard(self):
        with self.assertRaises(ValueError):
            evaluate(self.bundle, {**self.selection, "selected": "altered"})
        groups = breakdown(self.bundle, self.rows)
        for key in ("seen", "unseen", "missing", "stale", "drift", "outlier", "disruption"):
            self.assertGreater(groups[key]["route"]["n"], 0)
        self.assertEqual(groups["stale"]["linear_memory"]["n"], len(self.rows))

    def test_http(self):
        x = asdict(self.rows[0].x)
        x.update(at=split("validation")[1], delivery="demo-1")
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}/v1/eta"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        def post(payload):
            req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=10) as reply:
                    return json.load(reply)
            except urllib.error.HTTPError as error:
                return error.code
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(.1)
            self.assertTrue(server.started)
            data = post(x)
            self.assertEqual(data["model"], self.selection["selected"])
            self.assertLessEqual(data["interval90"][0], data["seconds"])
            self.assertGreaterEqual(data["interval90"][1], data["seconds"])
            for wrong in (dict(x, tenant="operational"), dict(x, available=x["at"]+1),
                          dict(x, actual=34), dict(x, at=0, available=0)):
                self.assertEqual(post(wrong), 422)
            app.state.bundle = None
            self.assertTrue(post(x)["fallback"])
            url = url.replace("/v1/eta", "/v1/anomaly/evaluate")
            obj = dict(order="o", driver="d", zone=1)
            e = dict(obj, tenant="synthetic", source="simulation", event="ping",
                     occurred=1, received=1, duty="driving", state="assigned")
            payload = dict(objects=[obj], events=[e], as_of=1)
            result = post(payload)
            self.assertEqual(result["incidents"][0]["reason"], "missing")
            self.assertEqual(post(dict(payload, events=[dict(e, tenant="live")])), 422)
            self.assertEqual(post(dict(payload, events=[dict(e, driver="other")])), 403)
            self.assertEqual(post(dict(payload, events=[e, dict(e, duty="waiting")])), 422)
            self.assertEqual(post(dict(payload, action="cancel")), 422)
        finally:
            server.should_exit = True
            thread.join(10)
            sock.close()


if __name__ == "__main__":
    unittest.main()
