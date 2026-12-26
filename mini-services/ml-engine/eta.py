"""CPU-only residual fits and split conformal intervals in seconds."""
import math
import statistics
import numpy as np
import xgboost as xgb
from research import SEED, VERSION, duration, features, fingerprint, memory, observe

MODELS = ("route", "median", "linear", "linear_memory", "boost", "boost_memory")


def scores(actual, predicted, width):
    errors = np.asarray(predicted)-np.asarray(actual)
    absolute = np.abs(errors)
    return dict(n=len(errors), mae=float(absolute.mean()), rmse=float(np.sqrt((errors**2).mean())),
                median=float(np.median(absolute)), p90=float(np.quantile(absolute, .9)),
                bias=float(errors.mean()), coverage=float((absolute <= width).mean()), half_width=width)


def vector(x, history, augmented):
    base = features(x)
    if augmented:
        m = memory(x, history)
        base.extend([m.estimate, m.uncertainty, m.support])
    return base


def estimate(bundle, name, inputs):
    if name == "route":
        return [x.route for x in inputs]
    if name == "median":
        return [bundle["median"]]*len(inputs)
    matrix = np.asarray([vector(x, bundle["history"], name.endswith("_memory")) for x in inputs])
    if name.startswith("linear"):
        residual = np.column_stack((np.ones(len(inputs)), matrix)) @ bundle[name]
    else:
        residual = bundle[name].inplace_predict(matrix)
    return [max(0, round(x.route+float(r))) for x, r in zip(inputs, residual)]


def train(rows, calibration):
    if (not rows or not calibration or any(r.partition != "train" for r in rows)
            or any(r.partition != "calibrate" for r in calibration)
            or len({r.x.delivery for r in rows+calibration}) != len(rows+calibration)):
        raise ValueError("Fit/calibration partition violation")
    target = np.array([duration(r)-r.x.route for r in rows])
    history = [observe(r) for r in rows]
    bundle = dict(median=statistics.median(duration(r) for r in rows), history=history,
                  widths={}, provenance=fingerprint([VERSION, SEED, rows, calibration, xgb.__version__]))
    for suffix in ("", "_memory"):
        matrix = np.asarray([vector(r.x, history, bool(suffix)) for r in rows])
        bundle["linear"+suffix] = np.linalg.lstsq(
            np.column_stack((np.ones(len(rows)), matrix)), target, rcond=None)[0]
        bundle["boost"+suffix] = xgb.train(
            dict(objective="reg:squarederror", max_depth=3, eta=.1, seed=SEED, nthread=1, tree_method="hist"),
            xgb.DMatrix(matrix, label=target, nthread=1), num_boost_round=40)
    for name in MODELS:
        values = estimate(bundle, name, [r.x for r in calibration])
        errors = sorted(abs(duration(r)-p) for r, p in zip(calibration, values))
        bundle["widths"][name] = errors[math.ceil(.9*(len(errors)+1))-1]
    bundle["provenance"] = fingerprint(dict(data=bundle["provenance"], numpy=np.__version__,
        linear=bundle["linear"].tolist(), linear_memory=bundle["linear_memory"].tolist(),
        boost=bundle["boost"].save_raw().hex(), boost_memory=bundle["boost_memory"].save_raw().hex(),
        widths=bundle["widths"]))
    return bundle


def compare(bundle, rows):
    return {name: scores([duration(r) for r in rows], estimate(bundle, name, [r.x for r in rows]),
                         bundle["widths"][name]) for name in MODELS}


def select(results):
    return min(MODELS, key=lambda name: results[name]["mae"])


def predict(bundle, x):
    features(x)
    name = bundle.get("selected", "route") if bundle else "route"
    try:
        value = estimate(bundle, name, [x])[0]
        width = bundle["widths"][name] if bundle else None
    except (xgb.core.XGBoostError, ArithmeticError, KeyError, ValueError):
        name, value, width = "route", x.route, None
    info = memory(x, bundle["history"] if bundle else [])
    return dict(version=VERSION, model=name, provenance=bundle["provenance"] if bundle else None,
                route_source=x.route_source, seconds=value, fallback=name == "route",
                interval90=None if width is None else [max(0, value-width), value+width],
                support=info.support, memory_uncertainty=info.uncertainty, age_seconds=info.age_seconds)
