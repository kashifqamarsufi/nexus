"""Direct count models for each horizon. All fitting precedes interval calibration."""
import math
import numpy as np
from scipy.optimize import minimize
from scipy.special import xlogy
import xgboost as xgb
from demand import Forecast, ZONES, START, STEP

# Half-hour origin indices. Last origin + 4 buckets + 2 late buckets precedes next phase.
PERIODS = ((48, 21*48-6), (21*48, 28*48-6), (28*48, 35*48-6), (35*48, 42*48-6))
HORIZONS = (1, 2, 4)
PARAMS = dict(objective="count:poisson", max_depth=3, eta=.12, nthread=1, seed=6107)
ROUNDS = 50


def radius(errors):
    return float(np.sort(errors)[math.ceil(.9*(len(errors)+1))-1])


def metrics(y, p, width):
    y, p = np.asarray(y), np.asarray(p)
    e = abs(y-p)
    # Numerical floor only for the logarithm of a zero prediction.
    return dict(n=len(y), mae=float(e.mean()), wape=float(e.sum()/y.sum()) if y.sum() else None,
                deviance=float(2*np.mean(xlogy(y, y/np.maximum(p, 1e-9))-y+p)),
                coverage=float(np.mean(e <= width)), radius=width)


def predict(model, x, h):
    try:
        values = np.asarray(model(x), dtype=float)
        if values.shape == (len(x),) and np.isfinite(values).all() and (values >= 0).all():
            return values, False
    except (TimeoutError, OSError, xgb.core.XGBoostError, FloatingPointError):
        pass
    return h*x[:, 0], True


def issue(i, x, h, name, model, width):
    values, failed = predict(model, x, h)
    return [Forecast(START+i*STEP, z, h*30, float(p), max(0., float(p)-width), float(p)+width,
                     "last" if failed else name, failed or not bool(x[z, 9]))
            for z, p in enumerate(values)]


def models(x, y, h):
    if not len(y):
        raise ValueError("No observed training labels")
    baselines = {"last": lambda a: h*a[:, 0], "seasonal": lambda a: a[:, 10:10+h].sum(axis=1),
                 "rolling": lambda a: h*a[:, 1]}
    if not np.any(y):
        return {**baselines, "zero_history": lambda a: np.zeros(len(a))}
    mean, scale = x.mean(axis=0), np.maximum(x.std(axis=0), 1.)
    def design(a):
        return np.column_stack((np.ones(len(a)), (a-mean)/scale))
    z = design(x)
    def loss(w):
        eta = z@w
        mu = np.exp(eta)
        return (mu-y*eta).sum()+.5*w@w, z.T@(mu-y)+w
    result = minimize(loss, np.zeros(z.shape[1]), jac=True, method="L-BFGS-B")
    if not result.success:
        raise ValueError(result.message)
    booster = xgb.train(PARAMS, xgb.DMatrix(x, label=y, nthread=1), num_boost_round=ROUNDS)
    return {**baselines, "poisson": lambda a: np.exp(design(a)@result.x),
            "boost": booster.inplace_predict}


def rows(data, period, h):
    keys = [(i, z) for i in range(*period) for z in ZONES]
    x = np.array([data.features(i, z) for i, z in keys])
    y = np.array([data.target(i, z, h) for i, z in keys], dtype=float)
    return np.array(keys), x, y


def evaluate(keys, y, p, width):
    at, zone = keys.T
    known = np.isfinite(y)
    result = {"missing": int((~known).sum())}
    def add(label, mask):
        take = known & mask
        result[label] = metrics(y[take], p[take], width) if take.any() else None
    add("all", known)
    for z in ZONES:
        add(f"zone{z}", zone == z)
    slot = at % 48
    peak = ((slot >= 22) & (slot < 28)) | ((slot >= 35) & (slot < 41))
    add("peak", peak)
    add("off_peak", ~peak)
    for day in np.unique(at//48):
        add(f"day{day}", at//48 == day)
    return result


def fit_horizon(data, h):
    _, x, y = rows(data, PERIODS[0], h)
    known = np.isfinite(y)
    fitted = models(x[known], y[known], h)
    _, cx, cy = rows(data, PERIODS[1], h)
    keys, vx, vy = rows(data, PERIODS[2], h)
    valid = np.isfinite(cy)
    scores = {}
    for name, model in fitted.items():
        cal, bad = predict(model, cx, h)
        val, failed = predict(model, vx, h)
        if bad or failed:
            raise ValueError(f"Unqualified {name}")
        width = radius(abs(cal[valid]-cy[valid]))
        scores[name] = evaluate(keys, vy, val, width)
    def criterion(name):
        m = scores[name]["all"]
        return m["mae"], m["deviance"], name
    return fitted, scores, min(scores, key=criterion)
