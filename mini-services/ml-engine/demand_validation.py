"""Historical refits only. No test-period generation or changes to the frozen policy."""
import argparse
import json
from pathlib import Path

import numpy as np

from demand import START, STEP, synthetic
from demand_experiment import dataset, verify
from forecast import HORIZONS, PERIODS, evaluate, models, predict, radius, rows
from research import fingerprint

WEEK = 7*48
GAP = max(HORIZONS)+2  # maximum outcome window plus source completeness delay
FOLDS = tuple(((48, t-WEEK-GAP), (t-WEEK, t-GAP), (t, t+WEEK-GAP))
              for t in (2*WEEK, 3*WEEK, 4*WEEK))


def check_fold(data, fold):
    train, calibration, validation = fold
    end = validation[0]+WEEK
    if end > min(PERIODS[-1][0], len(data.buckets)):
        raise ValueError("Outside development history")
    for (start, stop), boundary in zip(fold, (calibration[0], validation[0], end)):
        if not 48 <= start < stop <= boundary-GAP:
            raise ValueError("Invalid origin gap")
        # Include every bucket needed for the last origin, even its fourth half-hour.
        if data.ready[start:stop+max(HORIZONS)-1].max() > START+boundary*STEP:
            raise ValueError("Label not yet mature")


def diagnostics(keys, y, p, width):
    slot = keys[:, 0] % 48
    known = np.isfinite(y)
    peak = known & (((slot >= 22) & (slot < 28)) | ((slot >= 35) & (slot < 41)))
    sparse = known & (keys[:, 1] == 3)
    errors = y-p
    return dict(peak_above=int((errors[peak] > width).sum()),
                peak_below=int((errors[peak] < -width).sum()),
                peak_p90=float(np.quantile(abs(errors[peak]), .9)) if peak.any() else None,
                sparse_zero=int((y[sparse] == 0).sum()), sparse_volume=int(y[sparse].sum()),
                sparse_error=float(abs(errors[sparse]).sum()),
                sparse_zero_error=float(p[sparse & (y == 0)].sum()))


def backtest(data, selection):
    verify(selection["dataset"], dataset(data))
    results = []
    for fold in FOLDS:
        check_fold(data, fold)
        train, calibration, validation = fold
        for h in HORIZONS:
            _, x, y = rows(data, train, h)
            ck, cx, cy = rows(data, calibration, h)
            keys, vx, vy = rows(data, validation, h)
            known, valid = np.isfinite(y), np.isfinite(cy)
            scores, details = {}, {}
            for name, model in models(x[known], y[known], h).items():
                cp, bad = predict(model, cx, h)
                vp, failed = predict(model, vx, h)
                if bad or failed:
                    raise ValueError("Cannot attribute fallback to fitted model")
                width = radius(abs(cy[valid]-cp[valid]))
                scores[name] = evaluate(keys, vy, vp, width)
                details[name] = dict(calibration=diagnostics(ck, cy, cp, width),
                                     validation=diagnostics(keys, vy, vp, width))
            if fold == FOLDS[-1]:
                verify(selection["scores"][str(h*30)], scores)
            results.append(dict(periods=fold, minutes=h*30, training_n=int(known.sum()),
                                calibration_n=int(valid.sum()), scores=scores, details=details))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("selection", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.selection.read_text())
    results = backtest(synthetic(35), manifest)
    report = dict(selection=fingerprint(manifest), folds=results)
    with args.output.open("x") as stream:
        json.dump(report, stream, sort_keys=True, allow_nan=False)
    print("Historical refits", len(results), fingerprint(report))
    for r in results:
        print(r["periods"][2][0]//48, r["minutes"],
              {k: round(v["all"]["mae"], 6) for k, v in r["scores"].items()},
              r["scores"]["boost"]["peak"]["coverage"], r["scores"]["boost"]["zone3"]["wape"])
