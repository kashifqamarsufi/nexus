import unittest
from dataclasses import replace
from fleet import Driver, Order, Hub, Frame, plan, check, candidates, carbon, matching, rollout, scenario
from fleet_models import fit, estimate, collect


class ContinuingWindows(unittest.TestCase):
    def test_clock_timeout_returns_feasible_greedy(self):
        from unittest.mock import patch
        f = Frame((Driver("a", 0, "van", 2, 3600),), (Hub("h", 0, 2),),
                  (Order("one", 2, 0, 2000), Order("two", 4, 0, 2000)))
        with patch("fleet.time.monotonic", side_effect=[0, .251]):
            routes, status = plan(f)
        self.assertEqual(status, "timeout")
        self.assertTrue(routes and check(f, routes))
        self.assertEqual(routes, plan(f, policy="greedy")[0])

    def test_trace_retains_decisions_and_event_order(self):
        from fleet_experiment import comparison_digest
        from research import fingerprint
        import json
        def trace(risk=.25, cost=90., driver="a", stops=("x", "y")):
            r = dict(driver=driver, orders=stops, predictions=[(risk, cost, "model")])
            return [dict(logs=[dict(chosen=[r], eligible=[r])], outcomes=["reject", "deliver"])]
        raw = trace()
        digest = comparison_digest(raw)
        self.assertEqual(raw, trace())
        self.assertEqual(digest, comparison_digest(json.loads(json.dumps(raw))))
        tiny = trace(.25000000000000006)
        self.assertNotEqual(fingerprint(raw), fingerprint(tiny))
        self.assertEqual(digest, comparison_digest(tiny))
        reordered = trace()
        reordered[0]["outcomes"].reverse()
        for changed in [reordered, trace(.25000000001), trace(cost=90.00000000001),
                        trace(driver="b"), trace(stops=("y", "x"))]:
            self.assertNotEqual(digest, comparison_digest(changed))

    def test_hysteresis_reprices_the_incumbent(self):
        from fleet import replan
        incumbent = Driver("first", 0, "van", 1, 3600)
        rival = replace(incumbent, id="second", busy=True)
        order = Order("fresh", 3, 0, 2100)
        f = Frame((incumbent, rival), (Hub("depot", 0, 2),), (order,))
        routes, _ = plan(f)
        for offset, expected in [(1, "first"), (10, "first"), (11, "second")]:
            # Each 100 m change costs 12 seconds. Exactly 120 s must not trigger churn.
            f = replace(f, drivers=(replace(incumbent, pos=offset), replace(rival, busy=False)))
            routes = replan(f, routes, set(), None)
            self.assertEqual(routes[0].driver, expected)
            self.assertTrue(check(f, routes))
        # A workload change affects price even with identical geometry.
        f = replace(f, drivers=(incumbent, replace(rival, busy=False, workload=4)))
        self.assertEqual(replan(f, routes, set(), None)[0].driver, "first")

    def test_rejection_pickup_new_demand_and_cancellation(self):
        from fleet import replan
        a = Driver("a", 0, "bike", 1, 2400)
        b = Driver("b", 4, "van", 2, 2400)
        hub = Hub("west", 0, 2)
        other = Hub("east", 12, 0)
        order = Order("first", 2, 0, 1100)
        f = Frame((a, b), (hub, other), (order,))
        routes, _ = plan(f)
        self.assertEqual(routes[0].driver, "a")
        # Rejection releases the offer. A leaves shift and B takes the next offer.
        f = replace(f, drivers=(replace(a, active=False), b),
                    orders=(replace(order, previous="a"),))
        routes = replan(f, routes, set(), None)
        locked, = routes
        self.assertEqual(locked.driver, "b")
        new = Order("new", 5, 20, 1400)
        # The current inventory already reflects B's pickup.
        f = Frame((a, replace(b, busy=True)), (replace(hub, stock=1), other),
                  (replace(order, picked=True), new))
        routes = replan(f, routes, {"first"}, None)
        self.assertEqual(routes[0], locked)
        self.assertEqual([r.orders for r in routes], [("first",), ("new",)])
        f = replace(f, hubs=(replace(hub, stock=0), replace(other, stock=1)))
        routes = replan(f, routes, {"first"}, None)
        self.assertEqual(routes[0], locked)
        self.assertEqual(routes[1].hub, "east")
        f = replace(f, orders=(replace(order, picked=True),))
        self.assertEqual(replan(f, routes, {"first"}, None), [locked])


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
