import unittest
from dataclasses import replace
import numpy as np


class HistoryTests(unittest.TestCase):
    def test_counts_and_watermark(self):
        from demand import Arrival, History, STEP, START
        rows = [Arrival(str(i), START+i, 0, state) for i, state in
                enumerate(("cancelled", "rejected", "unserved", "served"))]
        data = History(rows, 6, {(1, 0)}, {(0, 0): START+2*STEP})
        self.assertEqual(data.target(0, 0, 1), 4)
        self.assertIsNone(data.target(1, 0, 1))
        self.assertEqual(data.target(0, 1, 1), 0)
        self.assertEqual(data.features(1, 0)[0], 0)
        self.assertEqual(data.features(2, 0)[0], 4)
        with self.assertRaises(ValueError):
            data.features(2, -1)
        with self.assertRaises(ValueError):
            History(rows+rows, 6)
        with self.assertRaises(ValueError):
            History([replace(rows[0], zone=9)], 6)

    def test_as_of(self):
        from demand import synthetic, History, Arrival, START, STEP, zone
        a = synthetic(3)
        b = synthetic(4)
        self.assertEqual(a.events, synthetic(3).events)
        for z in range(4):
            self.assertEqual(a.features(110, z), b.features(110, z))
        self.assertEqual(History([], 4).features(0, 0)[0], 0)
        changed = History([Arrival("future", START+2*STEP, 0, "open")], 4)
        self.assertEqual(changed.features(2, 0), History([], 4).features(2, 0))
        self.assertEqual([zone(k) for k in (4, 5, 12, 13, 20, 21)], [0, 1, 1, 2, 2, 3])
        with self.assertRaises(ValueError):
            zone(25)

    def test_late_counts_are_neither_zero_nor_visible(self):
        from demand import Arrival, History, START, STEP
        data = History([Arrival("a", START, 0, "open")], 4, watermarks={(0, 0): START+3*STEP})
        self.assertEqual(data.features(2, 1)[4], 0)
        self.assertGreater(data.features(3, 1)[4], 0)
        self.assertEqual(data.features(2, 0)[3], 1)
        with self.assertRaises(ValueError):
            History([], 1, watermarks={(0, 0): START+4*STEP})


class ForecastTests(unittest.TestCase):
    def test_zero_training(self):
        from forecast import models
        x = np.zeros((32, 14))
        for model in models(x, np.zeros(len(x)), 1).values():
            np.testing.assert_array_equal(model(x), np.zeros(len(x)))

    def test_frozen_selection(self):
        from demand_experiment import verify
        verify({"model": "last"}, {"model": "last"})
        with self.assertRaises(ValueError):
            verify({"model": "last"}, {"model": "boost"})

    def test_daily_seasonal_and_cold_start(self):
        from demand import Arrival, History, START
        from forecast import issue
        data = History([Arrival("one", START, 1, "cancelled")], 60)
        x = np.array([data.features(48, z) for z in range(4)])
        self.assertEqual(x[1, 10], 1)
        fs = issue(48, x, 1, "last", lambda a: a[:, 0], 2.)
        self.assertFalse(fs[0].degraded)
        self.assertTrue(issue(0, np.zeros_like(x), 1, "last", lambda a: a[:, 0], 2.)[0].degraded)

    def test_metrics(self):
        from forecast import metrics
        r = metrics([0, 0], [0, 0], 0)
        self.assertIsNone(r["wape"])
        self.assertEqual(r["coverage"], 1)
        self.assertEqual(r["deviance"], 0)
        r = metrics([1, 3], [2, 2], 1)
        self.assertAlmostEqual(r["deviance"], np.log(.5)+3*np.log(1.5))
        self.assertEqual(r["wape"], .5)
        self.assertEqual(r["mae"], 1)

    def test_gap_and_fallback(self):
        from forecast import PERIODS, predict, radius
        for (_, end), (start, _) in zip(PERIODS, PERIODS[1:]):
            self.assertGreaterEqual(start-end, 6)
        self.assertEqual(radius(np.arange(10)), 9)
        def broken(x):
            raise TimeoutError
        x = np.zeros((2, 14))
        x[:, 0] = 3
        pred, degraded = predict(broken, x, 2)
        self.assertTrue(degraded)
        np.testing.assert_array_equal(pred, [6, 6])
        self.assertTrue(predict(lambda x: [-1, np.nan], x, 1)[1])


class RollingTests(unittest.TestCase):
    def test_expanding_origins(self):
        from demand_validation import FOLDS, check_fold
        from demand import synthetic, START, STEP
        from forecast import PERIODS
        data = synthetic(35)
        self.assertEqual([v[0] for _, _, v in FOLDS], [14*48, 21*48, 28*48])
        self.assertEqual(FOLDS[-1], PERIODS[:3])
        for train, cal, val in FOLDS:
            check_fold(data, (train, cal, val))
            self.assertEqual(train[0], 48)
            for (a, b), boundary in zip((train, cal, val), (cal[0], val[0], val[0]+336)):
                self.assertEqual(boundary-b, 6)
                self.assertLessEqual(data.ready[a:b+3].max(), START+boundary*STEP)
        train, cal, val = FOLDS[0]
        with self.assertRaises(ValueError):
            check_fold(data, ((48, train[1]+1), cal, val))
        with self.assertRaises(ValueError):
            check_fold(data, PERIODS[1:])
        data.ready[train[1]+2, 0] = START+cal[0]*STEP+1
        with self.assertRaises(ValueError):
            check_fold(data, FOLDS[0])

    def test_diagnostics(self):
        from demand_validation import diagnostics
        keys = np.array([[22, 3], [23, 3], [24, 0], [25, 3], [26, 3], [40, 0], [41, 0]])
        y = np.array([0., 2., 4., np.nan, 0., 0., 9.])
        p = np.array([.5, 1., 1., 50., 0., 2., 0.])
        r = diagnostics(keys, y, p, 1.)
        self.assertEqual(r["peak_above"], 1)
        self.assertEqual(r["peak_below"], 1)
        self.assertEqual(r["sparse_zero"], 2)
        self.assertEqual(r["sparse_volume"], 2)
        self.assertEqual(r["sparse_error"], 1.5)
        self.assertEqual(r["sparse_zero_error"], .5)

    def test_refits_match_original_validation(self):
        from demand_validation import backtest, FOLDS
        from demand_experiment import freeze
        from demand import synthetic
        from forecast import HORIZONS
        _, selection = freeze()
        results = backtest(synthetic(35), selection)
        self.assertEqual(len(results), 9)
        for h in HORIZONS:
            runs = [r for r in results if r["minutes"] == h*30]
            self.assertEqual([r["periods"] for r in runs], list(FOLDS))
            self.assertLess(runs[0]["training_n"], runs[1]["training_n"])
            self.assertLess(runs[1]["training_n"], runs[2]["training_n"])
            self.assertEqual(runs[-1]["scores"], selection["scores"][str(h*30)])
            for r in runs:
                self.assertEqual(set(r["scores"]), {"last", "rolling", "seasonal", "poisson", "boost"})
                for name, scores in r["scores"].items():
                    d = r["details"][name]["validation"]
                    misses = d["peak_above"]+d["peak_below"]
                    self.assertAlmostEqual(scores["peak"]["coverage"], 1-misses/scores["peak"]["n"])
                    self.assertAlmostEqual(scores["zone3"]["wape"], d["sparse_error"]/d["sparse_volume"])


class MoveTests(unittest.TestCase):
    def test_safety_and_cooldown(self):
        from reposition import moves
        from demand import Forecast
        from fleet import Driver
        d = Driver("a", 0, "van", 2, 3600)
        forecasts = [Forecast(0, z, 30, n, n, n, "last") for z, n in enumerate([0, 8, 0, 0])]
        def propose(driver=d, consent=("a",), recent=(), fs=forecasts):
            return moves("constrained", [driver], fs, consent, recent, 0)
        self.assertEqual(propose(), {"a": 1})
        for changes in [dict(busy=True), dict(active=False), dict(age=301), dict(age=-1),
                        dict(end=60), dict(capacity=0)]:
            self.assertFalse(propose(replace(d, **changes)))
        self.assertFalse(propose(consent=()))
        self.assertFalse(propose(recent=("a",)))
        self.assertFalse(propose(fs=[]))
        for change in [dict(lower=0), dict(at=-1), dict(degraded=True)]:
            self.assertFalse(propose(fs=[replace(f, **change) for f in forecasts]))
        self.assertFalse(propose(fs=[replace(f, count=float("nan")) for f in forecasts]))
        self.assertFalse(propose(fs=[replace(f, lower=1, count=1, upper=1) for f in forecasts]))

    def test_replay(self):
        from demand import synthetic, Forecast, START, STEP
        from reposition import simulate
        data = synthetic(2)
        fs = [[Forecast(START+i*STEP, z, 30, 4, 2, 6, "last") for z in range(4)]
              for i in range(48)]
        for policy in ("none", "demand", "constrained"):
            r = simulate(data, 0, fs, policy)
            self.assertEqual(r, simulate(data, 0, fs, policy))
            self.assertEqual(r["violations"], 0)
            self.assertEqual(r["served"]+r["unserved"]+r["cancelled"], r["arrivals"])
            self.assertEqual(sum(r["load"]), r["served"])
            self.assertLessEqual(r["utilization"], 1)
            if policy == "none":
                self.assertEqual(r["moves"], 0)


if __name__ == "__main__":
    unittest.main()
