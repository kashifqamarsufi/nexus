import unittest
from anomaly import Event, Monitor, Rules, distance


def sample(t, **values):
    fields = dict(tenant="synthetic", event=f"e{t}", order="o", driver="d", zone=0,
                  occurred=t, received=t, source="simulation", state="picked_up",
                  duty="driving", lat=0., lng=0., accuracy=5.)
    return Event(**{**fields, **values})


def monitor(n=1, **config):
    return Monitor({"o" if i == 0 else f"o{i}": ("d", 0) for i in range(n)},
                   Rules(**config), reviewer="operator")


def kinds(m):
    return [i.kind for i in m.incidents]


class Events(unittest.TestCase):
    def test_scope_time_and_input(self):
        for fields in (dict(tenant="live"), dict(lat=91), dict(lng=float("nan")),
                       dict(received=0), dict(accuracy=-1), dict(zone=-1), dict(arrived=3)):
            with self.assertRaises(ValueError):
                sample(2, **fields)
        m = monitor()
        for fields in (dict(driver="other"), dict(order="other"), dict(zone=1)):
            with self.assertRaises(PermissionError):
                m.ingest(sample(0, **fields))
        e = sample(60)
        self.assertEqual(m.ingest(e), "applied")
        self.assertEqual(m.ingest(e), "duplicate")
        with self.assertRaises(ValueError):
            m.ingest(sample(60, lng=.1))
        self.assertEqual(m.ingest(sample(5, received=61)), "late")
        self.assertFalse(m.incidents)

    def test_distance(self):
        self.assertAlmostEqual(distance(sample(0), sample(1, lng=.001)), 111.195, places=2)
        self.assertAlmostEqual(distance(sample(0, lng=179.999), sample(1, lng=-179.999)), 222.39, places=1)

    def test_quality_breaks_continuity(self):
        for kwargs in [dict(lat=None, lng=None), dict(accuracy=100.), dict(connected=False)]:
            m = monitor()
            for t in range(0, 601, 30):
                m.ingest(sample(t, **kwargs))
            self.assertEqual(kinds(m), ["quality"])
        m = monitor()
        m.ingest(sample(0))
        m.advance(200)
        m.ingest(sample(60, received=201))
        self.assertEqual(kinds(m), ["quality"])
        for t in range(210, 481, 30):
            m.ingest(sample(t))
        self.assertEqual(kinds(m), ["quality"])
        self.assertEqual(m.incidents[0].status, "resolved")

    def test_terminal(self):
        m = monitor()
        m.ingest(sample(0, state="delivered"))
        self.assertEqual(m.ingest(sample(20)), "terminal")
        m.advance(900)
        self.assertFalse(m.incidents)


class Detection(unittest.TestCase):
    def test_confirmed_pickup_wait_overrides_lagging_duty(self):
        m = monitor()
        for t in range(0, 721, 30):
            m.ingest(sample(t, state="assigned", duty="driving", arrived=0, ready=False))
        self.assertEqual(kinds(m), ["vendor"])

    def test_short_gaps_do_not_count_as_recovery(self):
        m = monitor()
        for t in range(0, 331, 30):
            m.ingest(sample(t))
        m.ingest(sample(360, lng=.001))
        m.ingest(sample(390, connected=False))
        self.assertEqual(m.incidents[0].status, "open")
        for t in (420, 450):
            m.ingest(sample(t, lng=t*.00001))
        self.assertEqual(m.incidents[0].status, "resolved")

    def test_expiry_is_not_new_cluster_evidence(self):
        m = monitor(12)
        for j in range(12):
            m.ingest(sample(j, order="o" if j == 0 else f"o{j}",
                            state="failed" if j >= 9 else "delivered"))
        self.assertFalse(m.incidents)
        m.advance(1801)
        self.assertFalse(m.incidents)

    def test_stall_and_exemptions(self):
        for duty in ("waiting", "pickup", "paused", "driving"):
            m = monitor()
            for t in range(0, 601, 30):
                m.ingest(sample(t, lng=.00002*(t % 7), duty=duty))
            self.assertEqual(kinds(m), ["stall"] if duty == "driving" else [])
        m = monitor()
        for t in range(0, 601, 30):
            m.ingest(sample(t, lng=t*.00001))
        self.assertFalse(m.incidents)

    def test_direction(self):
        for change in ({}, {"detour": True}, {"route": "b"}):
            m = monitor()
            for j in range(4):
                fields = dict(route="a", progress=500-60*j, lng=-.00054*j)
                if j >= 2:
                    fields.update(change)
                m.ingest(sample(30*j, **fields))
            self.assertEqual(kinds(m), [] if change else ["direction"])
        m = monitor()
        for j in range(4):
            m.ingest(sample(30*j, route="a", progress=500-60*j))
        self.assertFalse(m.incidents)

    def test_sla_and_lifecycle(self):
        m = monitor()
        for t in (0, 30, 60):
            m.ingest(sample(t, deadline=600, eta=500, margin=150))
        self.assertEqual(kinds(m), ["sla"])
        i, = m.incidents
        self.assertEqual(i.status, "open")
        with self.assertRaises(PermissionError):
            m.ack(i.id, "sensor", 61)
        m.ack(i.id, "operator", 61)
        m.ingest(sample(90, deadline=600, fallback=900))
        self.assertEqual(i.status, "acknowledged")
        for t in (120, 150):
            m.ingest(sample(t, deadline=600, fallback=100))
        self.assertEqual(i.status, "resolved")
        m.ingest(sample(180, deadline=600, fallback=900))
        self.assertEqual(len(m.incidents), 1)
        m.ingest(sample(300, deadline=600, fallback=900))
        self.assertEqual(kinds(m).count("sla"), 2)
        self.assertEqual([a.action for a in i.audit if a.action != "escalated"],
                         ["opened", "acknowledged", "resolved"])

    def test_vendor(self):
        for ready, expected in [(False, ["vendor"]), (None, []), (True, [])]:
            m = monitor()
            for t in range(0, 721, 30):
                m.ingest(sample(t, state="assigned", duty="pickup", arrived=0, ready=ready))
            self.assertEqual(kinds(m), expected)
        m = monitor()
        m.ingest(sample(650, state="assigned", duty="pickup", arrived=10, ready=False,
                        wait_p90=900, support=50, history_at=0))
        self.assertFalse(m.incidents)
        m.ingest(sample(680, state="assigned", duty="pickup", arrived=10, ready=False,
                        wait_p90=900, support=50, history_at=10))
        self.assertEqual(m.incidents[0].reason, "pickup_wait")

    def test_retransmission_and_jump(self):
        m = monitor()
        m.ingest(sample(0))
        self.assertEqual(m.ingest(sample(0, received=10)), "duplicate")
        m.ingest(sample(30, lng=1.))
        self.assertEqual(m.incidents[0].reason, "jump")

    def test_single_driver_cannot_count_two_terminal_events_for_one_object(self):
        m = monitor()
        m.ingest(sample(0, state="failed"))
        self.assertEqual(m.ingest(sample(1, state="failed")), "terminal")
        self.assertEqual(len(m.outcomes[0]), 1)

    def test_low_rate_and_window(self):
        m = monitor(30)
        for j in range(30):
            m.ingest(sample(j, order="o" if j == 0 else f"o{j}",
                            state="failed" if j >= 26 else "delivered"))
        self.assertFalse(m.incidents)
        m.advance(1900)
        self.assertFalse(m.outcomes[0])


class ReplayContract(unittest.TestCase):
    def test_isolated_replay(self):
        from service import evaluate_anomalies, app
        from anomaly import Replay
        from fastapi import HTTPException
        self.assertIn("/v1/anomaly/evaluate", app.openapi()["paths"])
        scope = [dict(order="o", driver="d", zone=0)]
        request = Replay(objects=scope, events=[sample(0)], as_of=160)
        a = evaluate_anomalies(request)
        self.assertEqual(a, evaluate_anomalies(request))
        self.assertEqual(a.incidents[0].kind, "quality")
        with self.assertRaises(HTTPException) as denied:
            evaluate_anomalies(Replay(objects=scope, events=[sample(0, driver="other")], as_of=160))
        self.assertEqual(denied.exception.status_code, 403)
        with self.assertRaises(ValueError):
            Replay(objects=scope, events=[sample(5)], as_of=0)

    def test_cluster(self):
        m = monitor(30)
        for j in range(10):
            e = sample(j, order="o" if not j else f"o{j}", state="failed" if j < 3 else "delivered")
            m.ingest(e)
            m.ingest(e)
            if j < 9:
                self.assertFalse(m.incidents)
        self.assertEqual(kinds(m), ["cluster"])
        for j in range(10, 23):
            m.ingest(sample(j, order=f"o{j}", state="delivered"))
        self.assertEqual(m.incidents[0].status, "resolved")
        m.advance(2000)
        self.assertEqual(len(m.incidents), 1)


class Evaluation(unittest.TestCase):
    def test_one_to_one_and_recovery(self):
        from anomaly_experiment import score
        labels = [("stall", "o", 10, 80, "high"), ("stall", "o", 200, 260, "warning")]
        alerts = [("stall", "o", 30, 100, "high"), ("stall", "o", 40, 85, "high"),
                  ("stall", "other", 30, 90, "high")]
        result = score(labels, alerts, 4)["stall"]
        self.assertEqual(result["missed"], 1)
        self.assertEqual(result["precision"], 1/3)
        self.assertEqual(result["recall"], .5)
        self.assertEqual(result["f1"], .4)
        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(result["latency_s"], 20)
        self.assertEqual(result["false_per_delivery"], .5)
        self.assertEqual(result["recovery"], 1.)
        self.assertEqual(result["severity_table"]["high"]["high"], 1)
        self.assertEqual(result["severity_table"]["high"]["warning"], 0)
        self.assertIsNone(score([], [], 1)["quality"]["recall"])
        for end in [79, None, 600]:
            result = score(labels, [("stall", "o", 20, end, "warning")], 1)["stall"]
            self.assertEqual(result["recovery"], 0.)
            self.assertEqual(result["severity_match"], 0.)
            self.assertEqual(result["severity_table"]["high"]["warning"], 1)

    def test_reproducibility_and_gate(self):
        from anomaly_experiment import evaluate, freeze, future
        a = evaluate("train", 2)
        self.assertEqual(a, evaluate("train", 2))
        b = evaluate("validation", 2)
        self.assertNotEqual(a["dataset"], b["dataset"])
        self.assertLess(a["end"], b["start"])
        for category, row in a["metrics"].items():
            self.assertGreater(row["labels"], 0, category)
            self.assertEqual(sum(a["errors"][category]["missed"].values()), row["missed"])
            self.assertEqual(sum(a["errors"][category]["false"].values()), row["false"])
        with self.assertRaises(ValueError):
            future({"changed": True}, freeze())

    def test_no_sla_input_and_old_vendor_history(self):
        m = monitor()
        m.ingest(sample(0, deadline=400))
        self.assertFalse(m.incidents)
        m.ingest(sample(30, deadline=400, eta=5, fallback=450))
        self.assertEqual(m.incidents[0].reason, "route_bound")
        m = monitor()
        m.ingest(sample(4000000, duty="pickup", state="assigned", arrived=3999350, ready=False,
                        wait_p90=2400, history_at=1, support=800))
        self.assertEqual(kinds(m), ["vendor"])


if __name__ == "__main__":
    unittest.main()
