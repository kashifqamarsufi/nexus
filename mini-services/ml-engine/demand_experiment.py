"""Freeze validation decisions before generating any future holdout events."""
import argparse
import json
from pathlib import Path
from demand import CENTRES, SEED, VERSION, synthetic
from forecast import PERIODS, HORIZONS, PARAMS, ROUNDS, fit_horizon, rows, predict, issue, evaluate
from reposition import POLICIES, simulate
from research import fingerprint


def verify(saved, current):
    if fingerprint(saved) != fingerprint(current):
        raise ValueError("Selection changed")


def dataset(data):
    return fingerprint([data.events, data.ready.tolist()])


def freeze():
    data = synthetic(35)
    sources = {name: fingerprint(Path(__file__).with_name(name).read_text(encoding="utf8"))
               for name in ("demand.py", "forecast.py", "reposition.py", "demand_experiment.py",
                            "fleet.py", "fleet_models.py", "research.py", "requirements.txt")}
    manifest = dict(version=VERSION, seed=SEED, centres=CENTRES, periods=PERIODS,
                    dataset=dataset(data), boost=PARAMS, rounds=ROUNDS,
                    criterion="validation MAE, deviance, name", selected={}, scores={},
                    policies=POLICIES, coverage=.9, sources=sources)
    models = {}
    for h in HORIZONS:
        fitted, scores, winner = fit_horizon(data, h)
        models[h] = fitted
        key = str(30*h)
        manifest["selected"][key] = winner
        manifest["scores"][key] = scores
    return models, manifest


def evaluate_future(models, manifest):
    data = synthetic(42)
    report = dict(selection=fingerprint(manifest), dataset=dataset(data), scores={})
    start, stop = PERIODS[-1]
    for h, fitted in models.items():
        keys, x, y = rows(data, PERIODS[-1], h)
        key = str(30*h)
        scores = report["scores"][key] = {}
        for name, model in fitted.items():
            p, failed = predict(model, x, h)
            if failed:
                raise ValueError("Cannot score fallback as model")
            width = manifest["scores"][key][name]["all"]["radius"]
            scores[name] = evaluate(keys, y, p, width)
        if h == 1:
            winner = manifest["selected"][key]
            width = manifest["scores"][key][winner]["all"]["radius"]
            fs = [issue(i, a, h, winner, fitted[winner], width)
                  for i, a in zip(range(start, stop), x.reshape(stop-start, len(CENTRES), -1))]
            report["forecast"] = fingerprint(fs)
            report["paired"] = {policy: simulate(data, start, fs, policy) for policy in POLICIES}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("selection", type=Path)
    parser.add_argument("--evaluate", type=Path)
    args = parser.parse_args()
    fitted, selection = freeze()
    if args.evaluate:
        verify(json.loads(args.selection.read_text()), selection)
        result = evaluate_future(fitted, selection)
        path = args.evaluate
        print(result["paired"])
    else:
        result, path = selection, args.selection
    with path.open("x") as stream:
        json.dump(result, stream, sort_keys=True, allow_nan=False)
    print(selection["selected"], result["dataset"], fingerprint(result))
    for key, values in result["scores"].items():
        print(key, {name: row["all"] for name, row in values.items()})
