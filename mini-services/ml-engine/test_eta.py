import unittest
from dataclasses import replace

from research import generate, observe, duration, memory, features, split, grid, fingerprint
from eta import train, scores, predict, select, compare


class Research(unittest.TestCase):
    def test_data(self):
        rows = generate("train")
        self.assertEqual(fingerprint(rows), fingerprint(generate("train")))
        self.assertEqual(len({r.x.driver for r in rows}), 4)
        self.assertGreaterEqual(len({r.x.site for r in rows}), 24)
        self.assertLess(max(r.end for r in rows), split("calibrate")[0])
        self.assertGreater(grid((1, 1), (0, 0)), grid((1, 0), (0, 0)))
        self.assertTrue(any(r.x.route_source.startswith("degraded") for r in rows))

    def test_time(self):
        row = generate("train")[0]
        self.assertEqual(duration(row), row.end-row.x.at)
        self.assertEqual(row.pickup, max(row.ready, row.arrived))
        with self.assertRaises(ValueError):
            features(replace(row.x, available=row.x.at+1))
        with self.assertRaises(ValueError):
            duration(replace(row, pickup=row.arrived-1))
        self.assertIsNone(observe(replace(row, parked=None)).parking)

    def test_asof(self):
        rows = generate("train")
        x = rows[-1].x
        old = observe(rows[0])
        x = replace(x, site=old.site, zone=old.zone)
        for bad in (replace(old, tenant="other"), replace(old, end=x.at),
                    replace(old, delivery=x.delivery), replace(old, end=x.at-100*86400)):
            self.assertEqual(memory(x, [bad]).support, 0)
        m = memory(x, [old])
        self.assertEqual(m.support, 1)
        self.assertGreater(m.uncertainty, 0)
        self.assertNotEqual(m.estimate, old.total)
        self.assertEqual(memory(replace(x, site="new"), [old]).support, 0)

    def test_scores(self):
        result = scores([10, 20], [12, 16], 2)
        self.assertEqual(result["mae"], 3)
        self.assertEqual(result["bias"], -1)
        self.assertAlmostEqual(result["rmse"], 10**0.5, places=4)
        self.assertEqual(result["coverage"], .5)

    def test_models(self):
        rows = generate("train")
        cal = generate("calibrate")
        val = generate("validation")
        with self.assertRaises(ValueError):
            train(rows+val, cal)
        a, b = train(rows, cal), train(rows, cal)
        self.assertEqual(a["provenance"], b["provenance"])
        results = compare(a, val)
        self.assertEqual(results, compare(b, val))
        self.assertTrue({"route", "median", "linear", "linear_memory", "boost", "boost_memory"} <= set(results))
        self.assertIn(select(results), results)
        x = val[0].x
        self.assertEqual(predict(None, x)["seconds"], x.route)
        self.assertEqual(predict(a, replace(x, site=None))["support"], 0)


if __name__ == "__main__":
    unittest.main()
