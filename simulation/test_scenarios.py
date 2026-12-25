import unittest
from copy import deepcopy
from scenarios import generate, validate, fingerprint, route, metrics, partition, read_manifest, ingest


class Acceptance(unittest.TestCase):
    def test_inputs(self):
        train = generate(17, "train")
        self.assertEqual(train, generate(17, "train"))
        self.assertNotEqual(fingerprint(train), fingerprint(generate(18, "train")))
        self.assertEqual(len(train["scenarios"]), 8)
        for field, value in (("class", "operational"), ("version", 0), ("split", "test")):
            with self.assertRaises(ValueError):
                validate(dict(train, **{field: value}))
        bad = deepcopy(train)
        bad["scenarios"][0]["orders"][0]["lng"] = 181
        with self.assertRaises(ValueError):
            validate(bad)

    def test_time(self):
        for split, following in (("train", "validation"), ("validation", "test")):
            start, end = partition(split)
            self.assertLess(end, partition(following)[0])
            with self.assertRaises(ValueError):
                metrics(split, [dict(arrival=start, decision=start, observed=start+1, end=start+2,
                                     driver="d", outcome="complete")])
            with self.assertRaises(ValueError):
                metrics(split, [dict(arrival=start, decision=start, observed=start, end=end,
                                     driver="d", outcome="complete")])

    def test_metrics(self):
        t = partition("train")[0]
        row = dict(arrival=t, decision=t+10, observed=t, end=t+90, driver="d", outcome="complete")
        rows = [row, dict(row, outcome="fail"), dict(row, driver=None, outcome=None, end=None, decision=None)]
        self.assertEqual(metrics("train", rows), dict(orders=3, delivered=1, failed=1,
                         pending=1, completion=1/3, mean_delivery_seconds=90))
        with self.assertRaises(ValueError):
            metrics("train", [dict(row, driver=None)])

    def test_route(self):
        seconds, source = route((0, 0), (0, 1))
        self.assertEqual(source, "degraded_haversine_30kmh")
        self.assertTrue(13342 <= seconds <= 13345)
        self.assertEqual(route((0, 0), (0, 1), lambda a, b: 100), (100, "adapter"))
        self.assertEqual(route((0, 0), (0, 1), lambda a, b: None)[0], seconds)

    def test_adapter(self):
        data = generate(42, "validation")
        manifest = dict(data=data, sha256=fingerprint(data))
        self.assertEqual(read_manifest(manifest), data)
        with self.assertRaises(ValueError):
            read_manifest(dict(manifest, sha256="0"*64))

    def test_observations(self):
        row = dict(id="abc", occurred=100, received=105, kind="gps", lat=0, lng=0)
        result = ingest([row], dict, "fixture", "synthetic", 105)
        self.assertEqual(result["records"], [row])
        for bad in (dict(row, received=106), dict(row, occurred=106), dict(row, lng=181),
                    dict(row, outcome="fail"), dict(row, lat=True)):
            with self.assertRaises(ValueError):
                ingest([bad], dict, "fixture", "synthetic", 105)
        with self.assertRaises(ValueError):
            ingest([row, row], dict, "fixture", "synthetic", 105)
        with self.assertRaises(ValueError):
            ingest([row], dict, "fixture", "operational", 105)


if __name__ == "__main__":
    unittest.main()
