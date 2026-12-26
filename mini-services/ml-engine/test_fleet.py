import unittest
from dataclasses import replace
from fleet import Driver, Order, Hub, Frame, plan, check, candidates, carbon, matching, rollout, scenario
from fleet_models import fit, estimate, collect


class Constraints(unittest.TestCase):
    def setUp(self):
        self.d = Driver("d", 0, "van", 4, 3600)
        self.h = Hub("w", 1, 4)
        self.o = Order("a", 2, 0, 2000)
        self.f = Frame((self.d,), (self.h,), (self.o,))

    def test_blocked(self):
        for changes in (dict(busy=True), dict(active=False), dict(age=301), dict(age=-1),
                        dict(capacity=0), dict(end=1)):
            self.assertFalse(plan(replace(self.f, drivers=(replace(self.d, **changes),)))[0])
        for hub in (replace(self.h, stock=0), replace(self.h, active=False)):
            self.assertFalse(plan(replace(self.f, hubs=(hub,)))[0])
        for order in (replace(self.o, due=1), replace(self.o, ready=4000),
                      replace(self.o, vehicle="bike"), replace(self.o, picked=True)):
            self.assertFalse(plan(replace(self.f, orders=(order,)))[0])
        self.assertFalse(plan(replace(self.f, paused=True))[0])

    def test_batch(self):
        for size in range(2, 5):
            f = replace(self.f, orders=tuple(replace(self.o, id=str(i), pos=2+i) for i in range(size)))
            routes, _ = plan(f)
            self.assertEqual(len(routes), 1)
            self.assertEqual(len(routes[0].orders), size)
            self.assertTrue(check(f, routes))
            self.assertFalse(check(f, routes*2))
            self.assertEqual(len(matching(f, candidates(f, None))[0].orders), 1)

    def test_priority_override_timeout(self):
        f = replace(self.f, orders=(self.o, replace(self.o, id="b", high=True)),
                    drivers=(replace(self.d, capacity=1),))
        routes, status = plan(f, budget=0)
        self.assertEqual(status, "timeout")
        self.assertEqual(routes[0].orders, ("b",))
        self.assertTrue(check(f, routes))
        self.assertEqual(routes, plan(f, budget=0)[0])
        self.assertFalse(plan(replace(f, drivers=(replace(self.d, busy=True),)))[0])
        forced = replace(self.o, override="missing")
        self.assertFalse(plan(replace(self.f, orders=(forced,)))[0])

    def test_carbon(self):
        self.assertEqual(carbon("van", 2)[0], 400)
        self.assertEqual(carbon("bike", 0)[0], 0)
        with self.assertRaises(ValueError):
            carbon("van", -1)

    def test_models(self):
        self.assertIsNone(fit([]))
        rows = collect("train")
        self.assertGreater(len(rows), 150)
        self.assertGreater(sum(r["failed"] for r in rows), 20)
        self.assertTrue(all(r["selected"] for r in rows))
        self.assertEqual(estimate(None, [60, 0, 0, 1, 0])[2], "fallback")

    def test_replay(self):
        from unittest.mock import patch
        frame = scenario(99)
        for policy in ("nearest", "weighted", "greedy", "joint"):
            a = rollout(frame, policy, None, 99)
            with patch("fleet.time.monotonic", side_effect=range(100000)):
                b = rollout(frame, policy, None, 99)
            self.assertEqual(a, b)
            self.assertEqual(a["violations"], 0)

    def test_uncertainty(self):
        from fleet import replan
        from fleet_models import qualify
        from fleet_experiment import freeze
        def down(_):
            raise TimeoutError
        self.assertEqual(plan(self.f, down), plan(self.f))
        routes, _ = plan(self.f)
        self.assertEqual(replan(self.f, routes, {"a"}, None), routes)
        self.assertEqual(replan(self.f, routes, set(), None), routes)
        better = replace(self.f, hubs=(Hub("alt", 0, 4),))
        self.assertEqual(replan(better, routes, set(), None)[0].hub, "alt")
        _, summary = qualify()
        self.assertGreater(summary["failures"], 20)
        self.assertEqual(summary["labels"], len(collect("train")))
        self.assertEqual(freeze()[1]["validation_violations"], 0)

    def test_ties_and_stock(self):
        f = replace(self.f, drivers=(replace(self.d, id="a"), replace(self.d, id="Z")),
                    hubs=(replace(self.h, stock=1),), orders=(self.o, replace(self.o, id="b")))
        for p in ("weighted", "nearest", "greedy", "joint"):
            result, _ = plan(f, policy=p)
            self.assertEqual(len(result), 1)
            self.assertTrue(check(f, result))
        self.assertEqual(plan(f, policy="weighted")[0][0].driver, "Z")

    def test_pause_and_load(self):
        override = replace(self.o, override="d")
        self.assertEqual(plan(replace(self.f, orders=(override,), paused=True))[0][0].driver, "d")
        large = Frame(tuple(replace(self.d, id=str(i)) for i in range(12)), (replace(self.h, stock=40),),
                      tuple(replace(self.o, id=str(i)) for i in range(32)))
        routes, status = plan(large, nodes=50)
        self.assertEqual(status, "timeout")
        self.assertTrue(check(large, routes))
        self.assertEqual(len(routes), 12)


if __name__ == "__main__":
    unittest.main()
