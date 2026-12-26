"""Selected-action estimates only. Failed means rejection or terminal failure."""
from functools import lru_cache
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
import xgboost as xgb

WINDOWS = {"train": (10000, 160), "calibration": (20000, 64), "validation": (30000, 64), "test": (40000, 80)}
RISK = ("historical", "logistic", "boost")
COST = ("historical", "linear", "boost")


@lru_cache(maxsize=4)
def collect(split):
    from fleet import scenario, rollout
    start, n = WINDOWS[split]
    return [row for seed in range(start, start+n)
            for row in rollout(scenario(seed), "weighted" if seed % 2 else "joint", None, seed)["observations"]]


def logistic(x, y):
    def obj(w):
        z = x@w
        return (np.logaddexp(0, z).sum()-y@z+.1*(w@w), x.T@(expit(z)-y)+.2*w)
    fit = minimize(obj, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B")
    if not fit.success:
        raise ValueError("Logistic fit failed")
    return fit.x


def fit(rows):
    if not rows:
        return None
    if any(not r["selected"] or not 10000 <= r["seed"] < 20000 for r in rows):
        raise ValueError("Training boundary")
    x = np.asarray([r["x"] for r in rows], dtype=float)
    y = np.asarray([r["failed"] for r in rows], dtype=float)
    # Rejected offers never traversed the route. Travel cost is unobserved.
    mask = np.array([r["seconds"] is not None for r in rows])
    if len(y) < 150 or min(y.sum(), len(y)-y.sum()) < 20 or mask.sum() < 100:
        return None
    cost = np.asarray([r["seconds"] for r in rows if r["seconds"] is not None])
    residual = cost-x[mask, 0]
    def boost(features, labels, objective):
        return xgb.train(dict(objective=objective, seed=571, nthread=1, max_depth=2, eta=.12),
                         xgb.DMatrix(features, label=labels, nthread=1), num_boost_round=24)
    z = design(x)
    return dict(rate=float(y.mean()), median=float(np.median(residual)), logistic=logistic(z, y),
                linear=np.linalg.lstsq(z[mask], residual, rcond=None)[0],
                classifier=boost(x, y, "binary:logistic"),
                regressor=boost(x[mask], residual, "reg:squarederror"))


def design(x):
    return np.column_stack([np.ones(len(x)), x/[300, 1, 1, 4, 1]])


def predictions(model, x):
    z = design(x)
    risk = dict(historical=np.full(len(x), model["rate"]), logistic=expit(z@model["logistic"]),
                boost=model["classifier"].inplace_predict(x))
    cost = dict(historical=x[:, 0]+model["median"], linear=x[:, 0]+z@model["linear"],
                boost=x[:, 0]+model["regressor"].inplace_predict(x))
    return risk, cost


def score(rows, model, calibrate=False):
    x = np.array([r["x"] for r in rows], dtype=float)
    y = np.asarray([r["failed"] for r in rows], dtype=float)
    times = np.array([r["seconds"] for r in rows], dtype=float)
    risk, cost = predictions(model, x)
    if calibrate:
        model["cal"] = {key: logistic(np.column_stack([np.ones(len(v)), v]), y)
                        for key, v in risk.items()}
    result = {"risk": {}, "cost": {}}
    for key, v in risk.items():
        a, b = model["cal"][key]
        p = expit(a+b*v)
        ece = sum(abs((p-y)[(p*10).astype(int) == k].sum()) for k in range(11))/len(p)
        result["risk"][key] = dict(brier=float(np.mean((y-p)**2)), ece=float(ece))
    for key, v in cost.items():
        result["cost"][key] = float(np.nanmean(abs(times-v)))
    return result


def qualify():
    rows = collect("train")
    model = fit(rows)
    if model is None:
        return None, {"labels": len(rows)}
    score(collect("calibration"), model, True)
    results = score(collect("validation"), model)
    safe = [k for k in RISK if results["risk"][k]["ece"] <= .08]
    if not safe:
        return None, results
    risk = min(safe, key=lambda k: results["risk"][k]["brier"])
    cost = min(COST, key=results["cost"].get)

    @lru_cache(maxsize=4096)
    def infer(vector):
        risks, costs = predictions(model, np.asarray([vector], dtype=float))
        a, b = model["cal"][risk]
        return (float(expit(a+b*risks[risk][0])), float(costs[cost][0]), risk+"+"+cost)
    return infer, dict(validation=results, labels=len(rows), failures=sum(r["failed"] for r in rows),
                       risk=risk, cost=cost)


def estimate(model, vector):
    if model:
        try:
            risk, cost, name = model(tuple(vector))
            if np.isfinite([risk, cost]).all() and 0 <= risk <= 1 and cost >= 0:
                return risk, cost, name
        except (TimeoutError, OSError, xgb.core.XGBoostError):
            pass
    return .25, vector[0]+120, "fallback"
