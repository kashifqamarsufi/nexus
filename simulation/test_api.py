"""Run with loopback PGHOST, PGPORT, PGUSER and PGPASSWORD. No pre-existing database is used."""
import json
import unittest
from scenarios import generate, fingerprint, read_manifest
from runner import evaluate, platform, simulate
import uuid


class Platform(unittest.TestCase):
    def test_shift_end(self):
        data = generate(17, "train")
        case = data["scenarios"][0]
        case["shift_end"] = case["orders"][0]["arrival"]
        data["scenarios"] = [case]
        with platform() as (request, query):
            report = simulate(data, request, query)
        self.assertEqual(report["metrics"]["pending"], 2)

    def test_shift_keeps_reservation(self):
        data = generate(17, "train")
        case = data["scenarios"][0]
        case["shift_end"] = case["orders"][0]["arrival"]+1
        data["scenarios"] = [case]
        with platform() as (request, query):
            report = simulate(data, request, query)
        self.assertEqual(report["metrics"]["delivered"], 1)
        self.assertEqual(report["metrics"]["pending"], 1)

    def test_clock(self):
        with platform() as (request, query):
            payload = dict(orderCode="time", vendorName="fixture", customerAddress="fixture",
                           pickupWarehouseId="w", customerLat=0, customerLng=1)
            key = uuid.uuid4()
            request("/v1/orders", None, payload, key=key, expected=(400,))
            request("/v1/orders", 100, payload, key=key)
            request("/v1/orders", 101, payload, key=key, expected=(409,))
            request("/v1/orders", 99, payload, key=uuid.uuid4(), expected=(409,))
            self.assertEqual(query("SELECT count(*) FROM ops.delivery"), "1")

    def test_paired(self):
        data = generate(17, "train")
        first = evaluate(data)
        second = evaluate(read_manifest(json.loads(json.dumps(dict(data=data, sha256=fingerprint(data))))))
        self.assertEqual(first, second)
        self.assertEqual(first["metrics"]["orders"], 20)
        self.assertEqual(first["metrics"]["failed"], 1)
        self.assertEqual(first["metrics"]["pending"], 9)
        self.assertEqual(first["metrics"]["delivered"], 10)
        self.assertFalse(any(e["scenario"] == "shortage" and e["kind"] == "gps" for e in first["events"]))
        self.assertEqual(sum(e["scenario"] == "shortage" and e["kind"] == "blocked" for e in first["events"]), 2)
        self.assertEqual(first["inputs"], fingerprint(data))
        self.assertTrue({"reject", "expire", "fail", "complete", "blocked"} <=
                        {event["kind"] for event in first["events"]})
        self.assertEqual(first["events"], sorted(first["events"], key=lambda e: e["time"]))
        self.assertEqual(first["replay"], first["states"])
        for row in first["rows"]:
            if row["driver"] is None:
                self.assertIsNone(row["outcome"])
        print("PASS paired baseline", first["metrics"], first["inputs"], fingerprint(first))
        validation = evaluate(generate(17, "validation"))
        self.assertNotEqual(first["inputs"], validation["inputs"])
        print("PASS validation", validation["metrics"], validation["inputs"], fingerprint(validation))
        with self.assertRaises(ValueError):
            evaluate(generate(17, "test"))
        with self.assertRaises(ValueError):
            evaluate(dict(data, **{"class": "operational"}))


if __name__ == "__main__":
    unittest.main()
